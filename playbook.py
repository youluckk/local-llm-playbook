#!/usr/bin/env python3
"""
Local LLM Playbook — Unified Web Dashboard & Headless CLI (zero external dependencies).

Usage:
  python3 playbook.py                         # Start Dashboard (auto-binds 0.0.0.0 in SSH, 127.0.0.1 locally)
  python3 playbook.py dashboard --lan         # Explicitly bind 0.0.0.0 (LAN / Tailscale reachable)
  python3 playbook.py dashboard --bg          # Run detached in background (survives SSH disconnect)
  python3 playbook.py stop                    # Stop a running dashboard cleanly & release GPU VRAM
  python3 playbook.py doctor                  # Detect hardware, tier, engine & recommended models
  python3 playbook.py setup                   # Auto-install official llama.cpp for your OS & GPU
  python3 playbook.py models [--all]          # List checksum-verified GGUF models for your PC
  python3 playbook.py download <model_id>     # Download + strictly verify a catalog model (verify_gguf.py)
  python3 playbook.py bench <model_id>        # Run headless benchmark suite (quick | standard | full)
  python3 playbook.py chat <model_id>         # Interactive streaming terminal chat with live tok/s
  python3 playbook.py results                 # List saved runs
  python3 playbook.py experiment energy <ids> # Speed and energy for the same job (also: offload, temperature)
  python3 playbook.py publish <run> --slug x  # Turn a run into a draft test sheet for the site
  python3 playbook.py report [--format md]    # Export a comparison of your runs
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.benchmarks import PRESETS, run_benchmark_suite
from core.catalog import (
    add_extra_model_dir,
    get_model_folders_info,
    list_models_for_hardware,
    remove_extra_model_dir,
    resolve_model_record,
)
from core.hardware import detect_hardware
from core.installer import detect_llama_server, download_verified_model, install_llama_cpp
from core.content import load_site_measures
from core.publish import publish_run
from core.reports import (
    compute_verdict,
    export_html,
    export_markdown,
    load_saved_runs,
)
from core.runner import EngineRunner
from core.security import TOKEN_ENV, session_token
from core.server import create_http_server


def is_ssh_session() -> bool:
    return bool(os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_CLIENT") or os.environ.get("SSH_TTY"))


def has_local_gui() -> bool:
    if is_ssh_session():
        return False
    if platform.system().lower() == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def detect_network_ips() -> dict[str, str | None]:
    """Best-effort detection of LAN and Tailscale IPv4 addresses for remote SSH access."""
    lan_ip: str | None = None
    ts_ip: str | None = None

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.5)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                lan_ip = ip
    except Exception:
        pass

    if not lan_ip and shutil.which("hostname"):
        try:
            out = subprocess.check_output(["hostname", "-I"], stderr=subprocess.DEVNULL, text=True, timeout=1.5).strip()
            for tok in out.split():
                if "." in tok and not tok.startswith("127.") and not tok.startswith("100."):
                    lan_ip = tok
                    break
        except Exception:
            pass

    if shutil.which("tailscale"):
        try:
            out = subprocess.check_output(["tailscale", "ip", "-4"], stderr=subprocess.DEVNULL, text=True, timeout=1.5).strip()
            if out:
                ts_ip = out.splitlines()[0].strip()
        except Exception:
            pass

    if lan_ip == ts_ip:
        lan_ip = None
    return {"tailscale": ts_ip, "lan": lan_ip}


def pid_file_for_port(port: int) -> Path:
    return Path(tempfile.gettempdir()) / f"local_llm_playbook_{port}.pid"


def log_file_for_port(port: int) -> Path:
    return Path(tempfile.gettempdir()) / f"local_llm_playbook_{port}.log"


def resolve_dashboard_host(args: argparse.Namespace) -> tuple[str, bool]:
    """Pick bind host: auto-bind 0.0.0.0 over SSH unless --local-only or explicit --host is given."""
    ssh = is_ssh_session()
    if getattr(args, "local_only", False):
        return "127.0.0.1", ssh
    if getattr(args, "lan", False):
        return "0.0.0.0", ssh
    if getattr(args, "host", None):
        return str(args.host), ssh
    return ("0.0.0.0" if ssh else "127.0.0.1"), ssh


def _spawn_background_dashboard(args: argparse.Namespace, bind_host: str, token: str) -> int:
    log_path = log_file_for_port(args.port)
    cmd = [
        sys.executable,
        str(ROOT / "playbook.py"),
        "dashboard",
        "--host",
        bind_host,
        "--port",
        str(args.port),
        "--llama-port",
        str(args.llama_port),
        "--idle-unload",
        str(args.idle_unload),
        "--no-stdin",
    ]
    # Le journal contient le lien d'accès : lisible par son propriétaire seulement.
    fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "wb") as lf:
        proc = subprocess.Popen(
            cmd,
            stdout=lf,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env={**os.environ, TOKEN_ENV: token},  # pas en argument : `ps` l'afficherait
        )
    # Wait briefly to confirm it stayed up and bound cleanly
    time.sleep(0.9)
    if proc.poll() is not None:
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-800:]
        print(f"[playbook] Failed to start background server (code {proc.returncode}):\n{tail}", file=sys.stderr)
        return 1

    ips = detect_network_ips()
    print("============================================================")
    print(f"  Local LLM Playbook running in background (PID {proc.pid})")
    print("============================================================")
    print(f"  Local     : http://127.0.0.1:{args.port}/?token={token}")
    if bind_host == "0.0.0.0":
        if ips["tailscale"]:
            print(f"  Tailscale : http://{ips['tailscale']}:{args.port}/?token={token}")
        if ips["lan"]:
            print(f"  LAN       : http://{ips['lan']}:{args.port}/?token={token}")
    print(f"  Logs      : {log_path}")
    print(f"  Stop      : ./start.sh stop  (or: python3 playbook.py stop --port {args.port})")
    print("============================================================")
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    bind_host, ssh = resolve_dashboard_host(args)
    try:
        token = session_token()
    except ValueError as exc:
        print(f"[playbook] {exc}", file=sys.stderr)
        return 2
    extra_dirs = [Path(os.path.expanduser(d)) for d in (getattr(args, "models_dir", None) or [])]
    if getattr(args, "bg", False):
        return _spawn_background_dashboard(args, bind_host, token)

    srv, state = create_http_server(
        ROOT,
        host=bind_host,
        port=args.port,
        llama_port=args.llama_port,
        idle_unload_s=args.idle_unload,
        extra_model_dirs=extra_dirs,
        token=token,
    )
    actual_port = srv.server_address[1]
    pf = pid_file_for_port(actual_port)
    try:
        pf.write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass

    hw = state.hw
    ips = detect_network_ips()
    user = getpass.getuser()
    ssh_host = ips["tailscale"] or ips["lan"] or "<server-ip>"

    print("============================================================")
    print("  Local LLM Playbook — Interactive Web Dashboard")
    print("============================================================")
    print(f"  Local      : http://127.0.0.1:{actual_port}/?token={token}")
    if bind_host == "0.0.0.0":
        if ips["tailscale"]:
            print(f"  Tailscale  : http://{ips['tailscale']}:{actual_port}/?token={token}")
        if ips["lan"]:
            print(f"  LAN        : http://{ips['lan']}:{actual_port}/?token={token}")
        if not ips["tailscale"] and not ips["lan"]:
            print(f"  Network    : http://<this-machine-ip>:{actual_port}/?token={token}")
    elif bind_host != "127.0.0.1":
        print(f"  URL        : http://{bind_host}:{actual_port}/?token={token}")
    if ssh:
        print("  SSH mode   : Auto-detected (browser launch skipped; bound to 0.0.0.0 unless --local-only)")
        print(f"  SSH tunnel : ssh -L {actual_port}:127.0.0.1:{actual_port} {user}@{ssh_host}")
    print("  Access     : the link contains a secret key. Anyone who has it controls the lab.")
    print(f"  Hardware   : {hw['gpu']['name']} ({hw['gpu']['backend'].upper()}) | RAM {hw['ram']['total_mib']/1024:.1f} GiB")
    print(f"  Tier       : {hw['tier']['label_en']}")
    print("  Quit       : Ctrl+C, Ctrl+D, or type 'q' + Enter (auto-unloads GPU VRAM)")
    print("============================================================", flush=True)

    # Only attempt to launch a desktop browser when a real local GUI is present (never over SSH!)
    if args.open and has_local_gui():
        try:
            webbrowser.open(f"http://127.0.0.1:{actual_port}/?token={token}")
        except Exception:
            pass

    stop_event = threading.Event()

    def _request_stop(_signum: int | None = None, _frame: Any = None) -> None:
        stop_event.set()

    signal.signal(signal.SIGINT, _request_stop)
    signal.signal(signal.SIGTERM, _request_stop)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, _request_stop)

    # Run HTTP server on a daemon thread so main thread handles SIGINT/SIGTERM/Ctrl+D cleanly with zero deadlock
    srv_thread = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True)
    srv_thread.start()

    # Watch stdin for Ctrl+D (EOF) or 'q' + Enter (works reliably in SSH sessions where Ctrl+C can be intercepted)
    def _watch_stdin() -> None:
        if getattr(args, "no_stdin", False):
            return
        try:
            fd = sys.stdin.fileno()
        except Exception:
            return
        while not stop_event.is_set():
            try:
                ready, _, _ = select.select([fd], [], [], 0.4)
            except Exception:
                return
            if not ready:
                continue
            try:
                chunk = os.read(fd, 256)
            except OSError:
                return
            if not chunk:
                # EOF (Ctrl+D)
                stop_event.set()
                return
            text = chunk.decode("utf-8", errors="ignore").strip().lower()
            if text in ("q", "quit", "exit", "\x03", "\x04"):
                stop_event.set()
                return

    if sys.stdin is not None and not getattr(args, "no_stdin", False):
        # Only watch stdin if it's a TTY OR a pipe (not /dev/null in background mode)
        try:
            st_mode = os.fstat(sys.stdin.fileno()).st_mode
            import stat as _stat
            if sys.stdin.isatty() or _stat.S_ISFIFO(st_mode):
                threading.Thread(target=_watch_stdin, daemon=True).start()
        except Exception:
            pass

    try:
        while not stop_event.is_set() and srv_thread.is_alive():
            stop_event.wait(0.25)
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        print("\n[playbook] Stopping server and releasing GPU VRAM...", flush=True)
        state.shutdown_requested.set()
        try:
            srv.shutdown()
            srv.server_close()
        except Exception:
            pass
        state.runner.shutdown()
        try:
            if pf.is_file() and pf.read_text(encoding="utf-8").strip() == str(os.getpid()):
                pf.unlink()
        except OSError:
            pass
        print("[playbook] Stopped cleanly.", flush=True)
    return 0


def cmd_stop(args: argparse.Namespace) -> int:
    pf = pid_file_for_port(args.port)
    if not pf.is_file():
        print(f"[playbook] No running dashboard PID file found for port {args.port}.")
        return 0
    try:
        pid = int(pf.read_text(encoding="utf-8").strip())
    except Exception:
        pf.unlink(missing_ok=True)
        return 0
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pf.unlink(missing_ok=True)
        print(f"[playbook] Stale PID {pid} cleaned up.")
        return 0
    for _ in range(30):
        # Check if PID exited, became a zombie, or removed its own PID file on clean exit
        if not pf.is_file():
            print(f"[playbook] Dashboard (PID {pid}) stopped cleanly and GPU VRAM released.")
            return 0
        try:
            os.kill(pid, 0)
            stat_p = Path(f"/proc/{pid}/stat")
            if stat_p.is_file() and ") Z " in stat_p.read_text(encoding="utf-8", errors="ignore"):
                pf.unlink(missing_ok=True)
                print(f"[playbook] Dashboard (PID {pid}) stopped cleanly and GPU VRAM released.")
                return 0
            time.sleep(0.15)
        except ProcessLookupError:
            pf.unlink(missing_ok=True)
            print(f"[playbook] Dashboard (PID {pid}) stopped cleanly and GPU VRAM released.")
            return 0
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    pf.unlink(missing_ok=True)
    print(f"[playbook] Dashboard (PID {pid}) force-stopped.")
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    hw = detect_hardware()
    eng = detect_llama_server(ROOT)
    models = list_models_for_hardware(ROOT / "models", hw, root_dir=ROOT)
    rec = [m for m in models["catalog"] if m["recommended_for_pc"]]
    installed = [m for m in models["catalog"] if m["installed"]] + models["local_custom"]

    print("=== Local LLM Playbook — Hardware & Environment Doctor ===")
    print(f"OS / Arch  : {hw['os']} ({hw['arch']}) — {hw['os_label']}")
    print(f"CPU        : {hw['cpu']['model']} ({hw['cpu']['physical_cores']}C / {hw['cpu']['logical_cores']}T)")
    print(f"System RAM : {hw['ram']['total_mib']/1024:.1f} GiB total ({hw['ram']['available_mib']/1024:.1f} GiB available)")
    print(f"GPU        : {hw['gpu']['name']} [{hw['gpu']['backend'].upper()}]")
    if hw["gpu"]["vram_total_mib"]:
        print(f"GPU Memory : {hw['gpu']['vram_total_mib']/1024:.1f} GiB ({hw['gpu']['vram_used_mib']} MiB currently used)")
    if hw["gpu"].get("cuda_version"):
        print(f"CUDA / Drv : CUDA {hw['gpu']['cuda_version']} (driver {hw['gpu']['driver_version']})")
    print(f"Tier       : {hw['tier']['label_en']}")
    print(f"llama.cpp  : {'READY -> ' + eng['path'] if eng['installed'] else 'NOT INSTALLED (run: python3 playbook.py setup)'}")
    folders = get_model_folders_info(ROOT)["folders"]
    print(f"Model Dirs : {', '.join(f['path'] for f in folders)}")
    print(f"Installed  : {len(installed)} model(s) ready")

    for adv in hw["advisories"]:
        print(f"[{adv['level'].upper()}] {adv['en']}")

    print("\nModels that suit this PC:")
    for m in rec[:6]:
        mark = "[READY]" if m["installed"] else f"[{m['size_gib']:4.1f} GiB]"
        feats = ", ".join(m.get("features") or [])
        print(
            f"  - {m['id']:26s} {mark:11s} {m['name']} | fit={m['plan']['fit']} | {feats}"
        )
    return 0


def cmd_folders(args: argparse.Namespace) -> int:
    if args.action == "add":
        if not args.path:
            print("Usage: playbook.py folders add /path/to/your/gguf/folder", file=sys.stderr)
            return 2
        info = add_extra_model_dir(ROOT, args.path)
        print(f"[folders] Linked read-only folder: {args.path}")
    elif args.action == "remove":
        if not args.path:
            print("Usage: playbook.py folders remove /path/to/folder", file=sys.stderr)
            return 2
        info = remove_extra_model_dir(ROOT, args.path)
        print(f"[folders] Unlinked folder: {args.path}")
    else:
        info = get_model_folders_info(ROOT)
    for f in info["folders"]:
        tag = "default" if f["is_default"] else "linked (read-only)"
        print(f"  - {f['path']}  [{tag}, {f['gguf_count']} model(s)]")
    return 0


def cmd_results(_args: argparse.Namespace) -> int:
    runs = load_saved_runs(ROOT / "results")
    for r in runs:
        print(f"{r['run_id']}\n    {r['model']['name']}  {r['summary'].get('avg_gen_tok_s')} tok/s  ({r['preset']})")
    if not runs:
        print("No saved run yet. Try: python3 playbook.py bench <model_id> --preset quick")
    return 0


def cmd_experiment(args: argparse.Namespace) -> int:
    from core import experiments

    hw = detect_hardware()
    try:
        if args.kind == "energy":
            res = experiments.energy(ROOT, hw, args.models, tokens=args.tokens or 500, port=args.llama_port)
        elif args.kind == "offload":
            res = experiments.offload(ROOT, hw, args.models[0], layers=args.layers, tokens=args.tokens or 128, port=args.llama_port)
        else:
            res = experiments.temperature(ROOT, hw, args.models[0], port=args.llama_port)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"[experiment] {exc}", file=sys.stderr)
        return 1
    print(f"Saved: {res['saved_path']}")
    if args.publish:
        try:
            print(f"Published: {experiments.publish_experiment(ROOT, res).relative_to(ROOT)}")
        except ValueError as exc:
            print(f"[experiment] {exc}", file=sys.stderr)
            return 1
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    try:
        files = publish_run(ROOT, args.run_id, args.slug)
    except (ValueError, OSError) as exc:
        print(f"[publish] {exc}", file=sys.stderr)
        return 1
    print("[publish] Draft created (hidden from the site while \"draft\" is true):")
    for f in files:
        print(f"  {f.relative_to(ROOT)}")
    return 0


def cmd_setup(_args: argparse.Namespace) -> int:
    hw = detect_hardware()

    def _cb(ev: dict[str, Any]) -> None:
        if ev.get("phase") == "downloading" and "percent" in ev:
            print(
                f"\r  downloading {ev.get('label', '')}: {ev['percent']:5.1f}% ({ev.get('speed_mb_s', 0)} MB/s)   ",
                end="",
                flush=True,
            )
        elif ev.get("message"):
            print(f"\n[setup] {ev['message']}", flush=True)

    info = install_llama_cpp(ROOT, hw, progress_cb=_cb)
    print(f"\n[setup] Done! llama-server -> {info['path']} ({info.get('version', '')})")
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    data = list_models_for_hardware(ROOT / "models", hw, root_dir=ROOT)
    items = data["catalog"] if args.all else [m for m in data["catalog"] if m["recommended_for_pc"] or m["installed"]]
    print(f"=== Checksum-pinned models (Tier: {hw['tier']['label_en']}) ===")
    print(f"{'ID':27s} {'SIZE':>8s} {'FIT':16s} {'STATUS':10s} FEATURES")
    print("-" * 98)
    for m in items:
        st = "LINKED" if m.get("is_external") else ("INSTALLED" if m["installed"] else ("RECOMMEND" if m["recommended_for_pc"] else "available"))
        feats = ", ".join(m.get("features") or [])
        print(f"{m['id']:27s} {m['size_gib']:6.2f}GB {m['plan']['fit']:16s} {st:10s} {feats}")
    if data["local_custom"]:
        print("\nAdditional local/linked .gguf models:")
        for m in data["local_custom"]:
            ast = "PASS" if (m["audit"] or {}).get("passed") else "NEEDS AUDIT"
            loc = "linked" if m.get("is_external") else "local"
            print(f"  - {m['id']} ({m['size_gib']:.2f} GiB, {loc}) [{ast}]")
    return 0


def cmd_download(args: argparse.Namespace) -> int:
    def _cb(ev: dict[str, Any]) -> None:
        if ev.get("phase") == "downloading" and "percent" in ev:
            eta = f"ETA {int(ev['eta_s'])}s" if ev.get("eta_s") else ""
            print(
                f"\r  downloading {ev.get('label', '')}: {ev['percent']:5.1f}% ({ev.get('speed_mb_s', 0)} MB/s) {eta}   ",
                end="",
                flush=True,
            )
        elif ev.get("phase") == "verifying" and "percent" in ev:
            print(f"\r  verifying SHA-256: {ev['percent']:5.1f}%   ", end="", flush=True)
        elif ev.get("message"):
            print(f"\n[download] {ev['message']}", flush=True)

    res = download_verified_model(args.model_id, ROOT / "models", addon=getattr(args, "addon", None), progress_cb=_cb)
    print(f"\n[download] Verified & saved: {res['path']}")
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    rec = resolve_model_record(args.model_id, ROOT / "models", hw, root_dir=ROOT)
    runner = EngineRunner(ROOT, port=args.llama_port, idle_unload_s=0)
    suites = [s.strip() for s in args.suites.split(",") if s.strip()]
    custom = [{"label": f"CLI Custom #{i+1}", "prompt": p} for i, p in enumerate(args.prompt or [])]

    def _cb(ev: dict[str, Any]) -> None:
        pct = ev.get("percent")
        prefix = f"[{pct:5.1f}%]" if isinstance(pct, (int, float)) else "[bench]"
        if ev.get("message"):
            print(f"{prefix} {ev['message']}", flush=True)

    try:
        report = run_benchmark_suite(
            runner,
            rec,
            hw,
            ROOT / "results",
            suites=suites,
            preset=args.preset,
            custom_prompts=custom,
            ctx_override=args.ctx,
            use_lora=bool(args.lora),
            spec_mode=args.spec,
            auto_unload=True,
            progress_cb=_cb,
        )
    finally:
        runner.shutdown()

    sm = report["summary"]
    print("\n=== Benchmark Summary ===")
    print(f"Model           : {report['model']['name']}")
    print(f"Avg Decode      : {sm['avg_gen_tok_s']} tok/s (Prefill: {sm['avg_prefill_tok_s']} tok/s)")
    print(f"Load Time       : {sm['load_s']}s | Total Duration: {sm['duration_s']}s")
    print(f"Peak VRAM / RAM : {sm['vram_peak_mib']} MiB / {sm['ram_peak_mib']} MiB")
    if sm.get("quality_score"):
        print(f"Practical Qual  : {sm['quality_score']} ({sm['quality_pass_rate_pct']}%)")
    if sm.get("freedom_refusals") is not None:
        print(f"Freedom Refusals: {sm['freedom_refusals']}")
    if sm.get("max_verified_ctx"):
        print(f"Verified Ctx    : {sm['max_verified_ctx']//1024}K tokens (hidden key found)")
    print(f"Saved JSON      : {report.get('saved_path')}")
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    rec = resolve_model_record(args.model_id, ROOT / "models", hw, root_dir=ROOT)
    runner = EngineRunner(ROOT, port=args.llama_port, idle_unload_s=0)
    print(f"[chat] Loading {rec['name']}...", flush=True)
    try:
        info = runner.load_model(rec, hw, ctx_override=args.ctx, use_lora=bool(args.lora), spec_mode=args.spec)
        print(f"[chat] Ready in {info['load_s']}s (ctx={info['ctx']}). Type 'exit' or Ctrl+D to quit.\n")
        history: list[dict[str, str]] = []
        while True:
            try:
                user_msg = input("you> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not user_msg:
                continue
            if user_msg.lower() in ("exit", "quit", "/exit", "/quit"):
                break
            history.append({"role": "user", "content": user_msg})
            print("ai> ", end="", flush=True)
            acc = []
            extra = None if args.thinking else {"chat_template_kwargs": {"enable_thinking": False}}
            for ev in runner.chat_completion_stream(history, max_tokens=args.max_tokens, temperature=args.temp, extra_body=extra):
                if ev["type"] == "delta" and ev.get("content"):
                    print(ev["content"], end="", flush=True)
                    acc.append(ev["content"])
                elif ev["type"] == "done":
                    print(f"\n    [{ev['gen_tok_s']} tok/s · TTFT {ev['ttft_s']}s · {ev['completion_tokens']} tok]\n")
            history.append({"role": "assistant", "content": "".join(acc)})
    finally:
        runner.shutdown()
        print("[chat] Unloaded GPU VRAM cleanly.")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    runs = load_saved_runs(ROOT / "results")
    site = load_site_measures()
    if args.format == "json":
        content = json.dumps({"hardware": hw, "verdict": compute_verdict(runs, hw), "runs": runs, "site": site}, indent=2)
    elif args.format == "html":
        content = export_html(runs, hw, site, lang=args.lang)
    else:
        content = export_markdown(runs, hw, site, lang=args.lang)

    if args.out:
        Path(args.out).write_text(content, encoding="utf-8")
        print(f"[report] Saved {args.format.upper()} report to {args.out}")
    else:
        print(content)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="playbook.py", description="Local LLM Playbook — Interactive Dashboard & CLI")
    sub = p.add_subparsers(dest="cmd")

    p_dash = sub.add_parser("dashboard", help="Launch the interactive local Web Dashboard (default)")
    p_dash.add_argument("--host", default=None, help="Bind host (default: 0.0.0.0 in SSH, 127.0.0.1 locally)")
    p_dash.add_argument("--lan", action="store_true", help="Bind to 0.0.0.0 (LAN / Tailscale reachable)")
    p_dash.add_argument("--local-only", action="store_true", help="Force bind to 127.0.0.1 even in SSH")
    p_dash.add_argument("--port", type=int, default=8090)
    p_dash.add_argument("--llama-port", type=int, default=8091)
    p_dash.add_argument("--idle-unload", type=int, default=600)
    p_dash.add_argument("--bg", action="store_true", help="Run detached in background (survives SSH disconnect)")
    p_dash.add_argument("--open", action="store_true", help="Open local desktop browser (skipped automatically in SSH)")
    p_dash.add_argument("--no-stdin", action="store_true", help="Disable stdin Ctrl+D / 'q' quit watcher")
    p_dash.add_argument("--models-dir", action="append", default=[], help="Additional read-only folder containing .gguf models")
    p_dash.set_defaults(func=cmd_dashboard)

    p_stop = sub.add_parser("stop", help="Stop a running dashboard cleanly and release GPU VRAM")
    p_stop.add_argument("--port", type=int, default=8090)
    p_stop.set_defaults(func=cmd_stop)

    p_fld = sub.add_parser("folders", help="Manage linked external GGUF model folders (read-only)")
    p_fld.add_argument("action", choices=["list", "add", "remove"], default="list", nargs="?")
    p_fld.add_argument("path", nargs="?", default=None)
    p_fld.set_defaults(func=cmd_folders)

    p_res = sub.add_parser("results", help="List saved benchmark runs")
    p_res.set_defaults(func=cmd_results)

    p_exp = sub.add_parser("experiment", help="Run a small reproducible experiment: energy, offload or temperature")
    p_exp.add_argument("kind", choices=["energy", "offload", "temperature"])
    p_exp.add_argument("models", nargs="+", help="Model IDs from `playbook.py models` (offload and temperature use the first one)")
    p_exp.add_argument("--tokens", type=int, default=None, help="Tokens to write per run")
    p_exp.add_argument("--layers", type=int, default=48, help="Number of layers of the model (offload)")
    p_exp.add_argument("--publish", action="store_true", help="Also update content/raw/, shown on the site's Measurements page")
    p_exp.add_argument("--llama-port", type=int, default=8191)
    p_exp.set_defaults(func=cmd_experiment)

    p_pub = sub.add_parser("publish", help="Turn a saved run into a draft test sheet for the site")
    p_pub.add_argument("run_id", help="Run ID from `playbook.py results`")
    p_pub.add_argument("--slug", required=True, help="Folder name of the sheet, e.g. qwen3-5-4b")
    p_pub.set_defaults(func=cmd_publish)

    p_doc = sub.add_parser("doctor", help="Inspect hardware, detected tier, engine, and model recommendations")
    p_doc.set_defaults(func=cmd_doctor)

    p_set = sub.add_parser("setup", help="Auto-install official ggml-org/llama.cpp binaries")
    p_set.set_defaults(func=cmd_setup)

    p_mod = sub.add_parser("models", help="List checksum-pinned models for your machine")
    p_mod.add_argument("--all", action="store_true", help="Show all tiers")
    p_mod.set_defaults(func=cmd_models)

    p_dl = sub.add_parser("download", help="Download and strictly verify a catalog model (or --addon lora|drafter)")
    p_dl.add_argument("model_id", help="Model ID from `playbook.py models` (e.g. gemma-4-e2b)")
    p_dl.add_argument("--addon", choices=["lora", "drafter"], default=None)
    p_dl.set_defaults(func=cmd_download)

    p_b = sub.add_parser("bench", help="Run headless benchmarks on a verified model")
    p_b.add_argument("model_id", help="Model ID (e.g. nemotron-cascade-3-heretic or local:my_model.gguf)")
    p_b.add_argument("--preset", choices=list(PRESETS.keys()), default="standard")
    p_b.add_argument("--suites", default="speed,long_context,quality")
    p_b.add_argument("--ctx", type=int, default=None)
    p_b.add_argument("--lora", action="store_true", help="Enable companion LoRA adapter if installed")
    p_b.add_argument("--spec", choices=["auto", "none", "ngram", "draft"], default="auto", help="Speculative decoding mode")
    p_b.add_argument("--prompt", action="append", default=[], help="Add custom prompt(s)")
    p_b.add_argument("--llama-port", type=int, default=8091)
    p_b.set_defaults(func=cmd_bench)

    p_c = sub.add_parser("chat", help="Interactive streaming terminal chat")
    p_c.add_argument("model_id")
    p_c.add_argument("--temp", type=float, default=0.6)
    p_c.add_argument("--max-tokens", type=int, default=1024)
    p_c.add_argument("--ctx", type=int, default=None)
    p_c.add_argument("--lora", action="store_true", help="Enable companion LoRA adapter if installed")
    p_c.add_argument("--spec", choices=["auto", "none", "ngram", "draft"], default="auto")
    p_c.add_argument("--no-thinking", dest="thinking", action="store_false", default=True)
    p_c.add_argument("--llama-port", type=int, default=8091)
    p_c.set_defaults(func=cmd_chat)

    p_r = sub.add_parser("report", help="Generate Markdown, HTML, or JSON comparative report")
    p_r.add_argument("--format", choices=["md", "html", "json"], default="md")
    p_r.add_argument("--lang", choices=["en", "fr"], default="en")
    p_r.add_argument("--out", default=None)
    p_r.set_defaults(func=cmd_report)

    return p


def main() -> int:
    parser = build_parser()
    if len(sys.argv) == 1:
        args = parser.parse_args(["dashboard"])
    elif sys.argv[1].startswith("-"):
        # Allow `./start.sh --lan`, `./start.sh --bg`, `./start.sh --port 9000` directly!
        args = parser.parse_args(["dashboard", *sys.argv[1:]])
    else:
        args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
