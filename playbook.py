#!/usr/bin/env python3
"""
Local LLM Playbook — Unified Web Dashboard & Headless CLI (zero external dependencies).

Usage:
  python3 playbook.py                         # Start interactive Web Dashboard on http://127.0.0.1:8090
  python3 playbook.py doctor                  # Detect hardware, tier, engine & recommended models
  python3 playbook.py setup                   # Auto-install official llama.cpp for your OS & GPU
  python3 playbook.py models [--all]          # List 100%-verified official GGUF models for your PC
  python3 playbook.py download <model_id>     # Download + strictly verify a catalog model (verify_gguf.py)
  python3 playbook.py bench <model_id>        # Run headless benchmark suite (quick | standard | full)
  python3 playbook.py chat <model_id>         # Interactive streaming terminal chat with live tok/s
  python3 playbook.py report [--format md]    # Export comparative report & hardware verdict
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import webbrowser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.benchmarks import PRESETS, run_benchmark_suite
from core.catalog import list_models_for_hardware, resolve_model_record
from core.hardware import detect_hardware
from core.installer import detect_llama_server, download_verified_model, install_llama_cpp
from core.reports import (
    compute_verdict,
    export_html,
    export_markdown,
    load_reference_baselines,
    load_saved_runs,
)
from core.runner import EngineRunner
from core.server import create_http_server


def cmd_dashboard(args: argparse.Namespace) -> int:
    srv, state = create_http_server(
        ROOT,
        host=args.host,
        port=args.port,
        llama_port=args.llama_port,
        idle_unload_s=args.idle_unload,
    )
    url = f"http://{args.host}:{args.port}/"
    hw = state.hw
    print("============================================================")
    print("  Local LLM Playbook — Interactive Web Dashboard")
    print("============================================================")
    print(f"  URL      : {url}")
    print(f"  Hardware : {hw['gpu']['name']} ({hw['gpu']['backend'].upper()}) | RAM {hw['ram']['total_mib']/1024:.1f} GiB")
    print(f"  Tier     : {hw['tier']['label_en']}")
    print("  Press Ctrl+C to stop cleanly (auto-unloads GPU VRAM).")
    print("============================================================", flush=True)

    if args.open:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def _handle_sig(_signum: int, _frame: Any) -> None:
        print("\n[playbook] Shutting down and releasing GPU memory...", flush=True)
        state.runner.shutdown()
        raise SystemExit(0)

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)
    try:
        srv.serve_forever()
    finally:
        state.runner.shutdown()
        srv.server_close()
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    hw = detect_hardware()
    eng = detect_llama_server(ROOT)
    models = list_models_for_hardware(ROOT / "models", hw)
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
    print(f"Installed  : {len(installed)} model(s) in models/")

    for adv in hw["advisories"]:
        print(f"[{adv['level'].upper()}] {adv['en']}")

    print("\nTop Recommended Verified Models for Your PC:")
    for m in rec[:6]:
        mark = "[INSTALLED]" if m["installed"] else f"[{m['size_gib']:4.1f} GiB]"
        print(
            f"  - {m['id']:22s} {mark:11s} {m['name']} ({m['quant']}) | "
            f"fit={m['plan']['fit']} | safe_ctx={m['plan']['recommended_ctx']//1024}K-{m['plan']['max_safe_ctx']//1024}K"
        )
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
    data = list_models_for_hardware(ROOT / "models", hw)
    items = data["catalog"] if args.all else [m for m in data["catalog"] if m["recommended_for_pc"] or m["installed"]]
    print(f"=== Verified Official Models (Tier: {hw['tier']['label_en']}) ===")
    print(f"{'ID':22s} {'SIZE':>8s} {'FIT':16s} {'CTX':>9s} {'STATUS':10s} NAME")
    print("-" * 92)
    for m in items:
        st = "INSTALLED" if m["installed"] else ("RECOMMEND" if m["recommended_for_pc"] else "available")
        ctx = f"{m['plan']['recommended_ctx']//1024}K-{m['plan']['max_safe_ctx']//1024}K"
        print(f"{m['id']:22s} {m['size_gib']:6.2f}GB {m['plan']['fit']:16s} {ctx:>9s} {st:10s} {m['name']} ({m['publisher']})")
    if data["local_custom"]:
        print("\nLocal .gguf files in models/:")
        for m in data["local_custom"]:
            ast = "PASS" if (m["audit"] or {}).get("passed") else "NEEDS AUDIT"
            print(f"  - {m['id']} ({m['size_gib']:.2f} GiB) [{ast}]")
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

    res = download_verified_model(args.model_id, ROOT / "models", progress_cb=_cb)
    print(f"\n[download] Verified & saved: {res['path']}")
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    rec = resolve_model_record(args.model_id, ROOT / "models", hw)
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
    if sm.get("max_verified_ctx"):
        print(f"Verified Ctx    : {sm['max_verified_ctx']//1024}K tokens (Needle PASS)")
    print(f"Saved JSON      : {report.get('saved_path')}")
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    hw = detect_hardware()
    rec = resolve_model_record(args.model_id, ROOT / "models", hw)
    runner = EngineRunner(ROOT, port=args.llama_port, idle_unload_s=0)
    print(f"[chat] Loading {rec['name']}...", flush=True)
    try:
        info = runner.load_model(rec, hw, ctx_override=args.ctx)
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
    baselines = load_reference_baselines(ROOT / "data")
    if args.format == "json":
        content = json.dumps({"hardware": hw, "verdict": compute_verdict(runs, hw), "runs": runs, "baselines": baselines}, indent=2)
    elif args.format == "html":
        content = export_html(runs, hw, baselines, lang=args.lang)
    else:
        content = export_markdown(runs, hw, baselines, lang=args.lang)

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
    p_dash.add_argument("--host", default="127.0.0.1")
    p_dash.add_argument("--port", type=int, default=8090)
    p_dash.add_argument("--llama-port", type=int, default=8091)
    p_dash.add_argument("--idle-unload", type=int, default=600)
    p_dash.add_argument("--open", action="store_true", help="Open browser automatically")
    p_dash.set_defaults(func=cmd_dashboard)

    p_doc = sub.add_parser("doctor", help="Inspect hardware, detected tier, engine, and model recommendations")
    p_doc.set_defaults(func=cmd_doctor)

    p_set = sub.add_parser("setup", help="Auto-install official ggml-org/llama.cpp binaries")
    p_set.set_defaults(func=cmd_setup)

    p_mod = sub.add_parser("models", help="List verified official models for your machine")
    p_mod.add_argument("--all", action="store_true", help="Show all tiers")
    p_mod.set_defaults(func=cmd_models)

    p_dl = sub.add_parser("download", help="Download and strictly verify a catalog model")
    p_dl.add_argument("model_id", help="Model ID from `playbook.py models` (e.g. qwen3-4b)")
    p_dl.set_defaults(func=cmd_download)

    p_b = sub.add_parser("bench", help="Run headless benchmarks on a verified model")
    p_b.add_argument("model_id", help="Model ID (e.g. qwen3-4b or local:my_model.gguf)")
    p_b.add_argument("--preset", choices=list(PRESETS.keys()), default="standard")
    p_b.add_argument("--suites", default="speed,long_context,quality")
    p_b.add_argument("--ctx", type=int, default=None)
    p_b.add_argument("--prompt", action="append", default=[], help="Add custom prompt(s)")
    p_b.add_argument("--llama-port", type=int, default=8091)
    p_b.set_defaults(func=cmd_bench)

    p_c = sub.add_parser("chat", help="Interactive streaming terminal chat")
    p_c.add_argument("model_id")
    p_c.add_argument("--temp", type=float, default=0.6)
    p_c.add_argument("--max-tokens", type=int, default=1024)
    p_c.add_argument("--ctx", type=int, default=None)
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
    else:
        args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
