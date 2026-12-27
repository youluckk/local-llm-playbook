"""Zero-dependency HTTP + SSE backend server powering the Local LLM Playbook Dashboard."""

from __future__ import annotations

import json
import mimetypes
import os
import queue
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

from core.benchmarks import PRESETS, run_benchmark_suite
from core.catalog import (
    CATALOG_BY_ID,
    add_extra_model_dir,
    get_model_dirs,
    list_models_for_hardware,
    remove_extra_model_dir,
    resolve_model_record,
    verify_model_file,
)
from core.hardware import detect_hardware, query_live_telemetry
from core.installer import (
    detect_llama_server,
    download_hub_file,
    download_verified_model,
    install_llama_cpp,
)
from core.content import load_glossary, load_site_measures
from core.hub import clean_repo_id, inspect_hf_repo_ggufs
from core.reports import (
    compute_verdict,
    export_html,
    export_markdown,
    load_saved_runs,
)
from core.runner import EngineRunner
from core.security import cookie_name, has_token, host_allowed, origin_allowed, same_token, session_token


class JobState:
    def __init__(self, job_id: str, kind: str, meta: dict[str, Any]) -> None:
        self.id = job_id
        self.kind = kind
        self.meta = meta
        self.status = "running"
        self.events: list[dict[str, Any]] = []
        self.subscribers: list[queue.Queue] = []
        self.cancel_event = threading.Event()
        self.lock = threading.Lock()
        self.created_at = time.time()

    def emit(self, event: dict[str, Any]) -> None:
        ev = dict(event)
        ev.setdefault("ts", round(time.time(), 2))
        with self.lock:
            self.events.append(ev)
            for q in list(self.subscribers):
                q.put(ev)

    def finish(self, status: str, payload: dict[str, Any] | None = None) -> None:
        with self.lock:
            self.status = status
            end_ev = {"phase": status, "final": True}
            if payload:
                end_ev.update(payload)
            self.events.append(end_ev)
            for q in list(self.subscribers):
                q.put(end_ev)
                q.put(None)

    def subscribe(self) -> tuple[list[dict[str, Any]], queue.Queue | None]:
        with self.lock:
            backlog = list(self.events)
            if self.status != "running":
                return backlog, None
            q: queue.Queue = queue.Queue()
            self.subscribers.append(q)
            return backlog, q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)


class PlaybookState:
    def __init__(
        self,
        root_dir: Path,
        llama_port: int = 8091,
        idle_unload_s: int = 600,
        extra_model_dirs: list[Path] | None = None,
        token: str | None = None,
    ) -> None:
        self.token = token or session_token()
        self.root_dir = root_dir.resolve()
        self.models_dir = self.root_dir / "models"
        self.results_dir = self.root_dir / "results"
        self.web_dir = self.root_dir / "web"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.extra_model_dirs = [p.resolve() for p in (extra_model_dirs or []) if p.is_dir()]

        self.hw = detect_hardware()
        self.runner = EngineRunner(self.root_dir, port=llama_port, idle_unload_s=idle_unload_s)
        self.jobs: dict[str, JobState] = {}
        self._jobs_lock = threading.Lock()
        self.shutdown_requested = threading.Event()

    def refresh_hardware(self) -> dict[str, Any]:
        self.hw = detect_hardware()
        return self.hw

    def start_job(self, kind: str, meta: dict[str, Any], worker: Callable[[JobState], Any]) -> JobState:
        job_id = uuid.uuid4().hex[:12]
        job = JobState(job_id, kind, meta)
        with self._jobs_lock:
            self.jobs[job_id] = job

        def _target() -> None:
            try:
                res = worker(job)
                job.finish("done", {"result": res})
            except InterruptedError as exc:
                job.finish("cancelled", {"message": str(exc)})
            except Exception as exc:
                job.finish("error", {"error": str(exc), "message": str(exc)})

        threading.Thread(target=_target, daemon=True).start()
        return job

    def get_job(self, job_id: str) -> JobState | None:
        with self._jobs_lock:
            return self.jobs.get(job_id)

    def active_jobs_summary(self) -> list[dict[str, Any]]:
        with self._jobs_lock:
            return [
                {"id": j.id, "kind": j.kind, "meta": j.meta, "status": j.status}
                for j in self.jobs.values()
                if j.status == "running"
            ]


LOCKED_PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Local LLM Playbook</title><body style="font:1.1rem/1.5 system-ui;max-width:36rem;margin:4rem auto;padding:0 1.25rem">
<h1>Accès protégé</h1><p>Ouvrez le lien complet affiché dans le terminal où le labo a été lancé. Il contient une clé, qui change à chaque lancement.</p>
<div lang="en"><h1>Access protected</h1><p>Open the full link shown in the terminal where the lab was started. It contains a key that changes on every start.</p></div>
"""


def make_handler(state: PlaybookState) -> type[BaseHTTPRequestHandler]:
    class PlaybookHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def end_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            # Aucune ressource extérieure : rien de ce qu'écrit un modèle ne peut appeler un autre site.
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            self.send_header("Referrer-Policy", "no-referrer")
            super().end_headers()

        def _authorized(self) -> bool:
            """À appeler avant toute lecture ou action. Répond elle-même en cas de refus."""
            parsed = urllib.parse.urlparse(self.path)
            port = self.server.server_address[1]
            home = self.command == "GET" and parsed.path == "/"
            if not host_allowed(self.headers.get("Host")):
                self._send_json(403, {"error": "Unknown host name. Use the address shown in the terminal."})
                return False
            # Un lien ouvert depuis une autre page (messagerie...) peut afficher l'accueil, rien de plus.
            if not origin_allowed(self.headers) and not (home and self.headers.get("Origin") is None):
                self._send_json(403, {"error": "Request from another website refused."})
                return False
            given = urllib.parse.parse_qs(parsed.query).get("token", [""])[0]
            if home and same_token(given, state.token):
                # Le jeton passe dans un cookie, et disparaît de la barre d'adresse et de l'historique.
                self.send_response(303)
                self.send_header("Set-Cookie", f"{cookie_name(port)}={state.token}; Path=/; HttpOnly; SameSite=Lax")
                self.send_header("Location", "/")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True
                return False
            if has_token(self.headers, port, state.token):
                return True
            if home:
                self._send_bytes(401, LOCKED_PAGE.encode("utf-8"), "text/html; charset=utf-8")
            else:
                self._send_json(401, {"error": "Access key missing or expired. Open the full link shown in the terminal."})
            return False

        def _send_json(self, code: int, obj: Any) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def _send_bytes(self, code: int, body: bytes, ctype: str, disposition: str | None = None) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            if disposition:
                self.send_header("Content-Disposition", disposition)
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def _read_json(self) -> dict[str, Any]:
            n = int(self.headers.get("Content-Length", "0") or "0")
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def _begin_sse(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

        def _send_sse(self, event_name: str, payload: dict[str, Any]) -> bool:
            try:
                data = json.dumps(payload, ensure_ascii=False)
                msg = f"event: {event_name}\ndata: {data}\n\n".encode("utf-8")
                self.wfile.write(msg)
                self.wfile.flush()
                return True
            except (BrokenPipeError, ConnectionResetError, OSError):
                return False

        def _serve_static(self, rel_path: str) -> None:
            clean = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
            if ".." in clean or clean.startswith("/"):
                self._send_json(403, {"error": "Forbidden"})
                return
            fpath = (state.web_dir / clean).resolve()
            if not str(fpath).startswith(str(state.web_dir.resolve())) or not fpath.is_file():
                self._send_json(404, {"error": "Not found"})
                return
            ctype, _ = mimetypes.guess_type(str(fpath))
            self._send_bytes(200, fpath.read_bytes(), (ctype or "application/octet-stream") + "; charset=utf-8")

        def do_GET(self) -> None:
            if not self._authorized():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json(200, {"ok": True, "runner": state.runner.status(state.hw)})
                    return

                if path == "/api/overview":
                    if qs.get("refresh") == ["1"]:
                        state.refresh_hardware()
                    runs = load_saved_runs(state.results_dir)
                    self._send_json(
                        200,
                        {
                            "hardware": state.hw,
                            "engine": detect_llama_server(state.root_dir),
                            "runner": state.runner.status(state.hw),
                            "models": list_models_for_hardware(
                                state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                            ),
                            "glossary": load_glossary(),
                            "presets": list(PRESETS.values()),
                            "runs_count": len(runs),
                            "active_jobs": state.active_jobs_summary(),
                        },
                    )
                    return

                if path == "/api/telemetry":
                    self._send_json(
                        200,
                        {
                            "telemetry": query_live_telemetry(state.hw),
                            "runner": state.runner.status(state.hw),
                            "active_jobs": state.active_jobs_summary(),
                        },
                    )
                    return

                if path == "/api/hub/inspect":
                    repo = (qs.get("repo") or [""])[0].strip()
                    if not repo:
                        self._send_json(400, {"error": "Missing repo parameter"})
                        return
                    self._send_json(200, inspect_hf_repo_ggufs(repo, state.hw))
                    return

                if path == "/api/results":
                    runs = load_saved_runs(state.results_dir)
                    site = load_site_measures()
                    verdict = compute_verdict(runs, state.hw)
                    self._send_json(
                        200,
                        {
                            "runs": runs,
                            "verdict": verdict,
                            "site": site,
                            "hardware": state.hw,
                        },
                    )
                    return

                if path == "/api/export":
                    fmt = (qs.get("format") or ["md"])[0].lower()
                    lang = (qs.get("lang") or ["en"])[0].lower()
                    runs = load_saved_runs(state.results_dir)
                    site = load_site_measures()
                    if fmt == "json":
                        bundle = {
                            "hardware": state.hw,
                            "verdict": compute_verdict(runs, state.hw),
                            "runs": runs,
                            "site": site,
                        }
                        self._send_bytes(
                            200,
                            json.dumps(bundle, indent=2, ensure_ascii=False).encode("utf-8"),
                            "application/json; charset=utf-8",
                            'attachment; filename="local-llm-playbook-report.json"',
                        )
                        return
                    if fmt == "html":
                        html_doc = export_html(runs, state.hw, site, lang=lang)
                        self._send_bytes(
                            200,
                            html_doc.encode("utf-8"),
                            "text/html; charset=utf-8",
                            'attachment; filename="local-llm-playbook-report.html"',
                        )
                        return
                    md_doc = export_markdown(runs, state.hw, site, lang=lang)
                    self._send_bytes(
                        200,
                        md_doc.encode("utf-8"),
                        "text/markdown; charset=utf-8",
                        'attachment; filename="local-llm-playbook-report.md"',
                    )
                    return

                if path.startswith("/api/jobs/") and path.endswith("/stream"):
                    job_id = path.split("/")[3]
                    job = state.get_job(job_id)
                    if not job:
                        self._send_json(404, {"error": f"Unknown job {job_id}"})
                        return
                    self._begin_sse()
                    backlog, q = job.subscribe()
                    try:
                        for ev in backlog:
                            if not self._send_sse("progress", ev):
                                return
                        if q is None:
                            return
                        last_ping = time.monotonic()
                        while not state.shutdown_requested.is_set():
                            try:
                                ev = q.get(timeout=1.0)
                            except queue.Empty:
                                if time.monotonic() - last_ping >= 12.0:
                                    if not self._send_sse("ping", {"ts": time.time()}):
                                        return
                                    last_ping = time.monotonic()
                                continue
                            if ev is None:
                                break
                            if not self._send_sse("progress", ev):
                                return
                    finally:
                        if q is not None:
                            job.unsubscribe(q)
                    return

                self._serve_static(path)
            except PermissionError as exc:
                self._send_json(403, {"error": str(exc)})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def do_POST(self) -> None:
            if not self._authorized():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            try:
                body = self._read_json()

                if path == "/api/engine/install":
                    job = state.start_job(
                        "install_engine",
                        {},
                        lambda j: install_llama_cpp(
                            state.root_dir, state.hw, progress_cb=j.emit, cancel_event=j.cancel_event
                        ),
                    )
                    self._send_json(200, {"job_id": job.id})
                    return

                if path == "/api/models/folders/add":
                    dir_path = (body.get("path") or "").strip()
                    if not dir_path:
                        self._send_json(400, {"error": "Folder path is required"})
                        return
                    info = add_extra_model_dir(state.root_dir, dir_path)
                    self._send_json(200, info)
                    return

                if path == "/api/models/folders/remove":
                    dir_path = (body.get("path") or "").strip()
                    info = remove_extra_model_dir(state.root_dir, dir_path)
                    self._send_json(200, info)
                    return

                if path == "/api/models/download":
                    model_id = body.get("model_id", "")
                    addon = body.get("addon")  # None | "lora" | "drafter"
                    if model_id not in CATALOG_BY_ID:
                        self._send_json(400, {"error": f"Unknown verified model_id: {model_id}"})
                        return
                    job = state.start_job(
                        "download_model",
                        {"model_id": model_id, "addon": addon},
                        lambda j: download_verified_model(
                            model_id, state.models_dir, addon=addon, progress_cb=j.emit, cancel_event=j.cancel_event
                        ),
                    )
                    self._send_json(200, {"job_id": job.id})
                    return

                if path == "/api/hub/import":
                    repo = (body.get("repo") or "").strip()
                    file_path = (body.get("file_path") or "").strip()
                    if repo:
                        repo = clean_repo_id(repo)
                    if not repo or not file_path:
                        self._send_json(400, {"error": "Both repo and file_path are required"})
                        return
                    job = state.start_job(
                        "hub_import",
                        {"repo": repo, "file_path": file_path},
                        lambda j: download_hub_file(
                            repo=repo,
                            file_path_in_repo=file_path,
                            models_dir=state.models_dir,
                            commit=body.get("commit"),
                            expected_sha256=body.get("sha256"),
                            expected_size=body.get("size_bytes"),
                            progress_cb=j.emit,
                            cancel_event=j.cancel_event,
                        ),
                    )
                    self._send_json(200, {"job_id": job.id})
                    return

                if path == "/api/models/audit":
                    model_id = body.get("model_id", "")
                    dirs = get_model_dirs(state.root_dir, extra_override=state.extra_model_dirs)
                    if model_id in CATALOG_BY_ID:
                        entry = CATALOG_BY_ID[model_id]
                        fpath = next((d / entry["file"] for d in dirs if (d / entry["file"]).is_file()), None)
                        if not fpath:
                            self._send_json(404, {"error": f"Model file not found: {entry['file']}"})
                            return
                        audit = verify_model_file(state.models_dir, fpath, expected_sha256=entry["sha256"], force=True)
                    elif model_id.startswith("local:"):
                        raw_name = model_id.split("local:", 1)[1]
                        fname = os.path.basename(raw_name)
                        if not fname or fname != raw_name:
                            self._send_json(400, {"error": "Invalid filename"})
                            return
                        fpath = next((d / fname for d in dirs if (d / fname).is_file()), None)
                        if not fpath:
                            self._send_json(404, {"error": f"Local file not found: {fname}"})
                            return
                        audit = verify_model_file(state.models_dir, fpath, expected_sha256=None, force=True)
                    else:
                        self._send_json(400, {"error": f"Unknown model_id: {model_id}"})
                        return
                    self._send_json(200, {"model_id": model_id, "audit": audit})
                    return

                if path == "/api/models/delete":
                    model_id = body.get("model_id", "")
                    if model_id in CATALOG_BY_ID:
                        fname = CATALOG_BY_ID[model_id]["file"]
                        extra_names = [ef["file"] for ef in (CATALOG_BY_ID[model_id].get("extra_files") or [])]
                    elif model_id.startswith("local:"):
                        fname = os.path.basename(model_id.split("local:", 1)[1])
                        extra_names = []
                    else:
                        self._send_json(400, {"error": f"Unknown model_id: {model_id}"})
                        return
                    fpath = state.models_dir / fname
                    if not fname or "/" in fname or "\\" in fname or fpath.parent.resolve() != state.models_dir.resolve():
                        self._send_json(403, {"error": "Invalid model path"})
                        return
                    if not (fpath.is_file() or fpath.is_symlink()):
                        self._send_json(
                            403,
                            {"error": "This model lives in a linked read-only external folder. Unlink the folder instead of deleting original files."},
                        )
                        return
                    if state.runner.active_model_id == model_id:
                        state.runner.unload()
                    fpath.unlink()
                    for en in extra_names:
                        ep = state.models_dir / os.path.basename(en)
                        if ep.is_file() or ep.is_symlink():
                            ep.unlink()
                    part = state.models_dir / (fname + ".part")
                    if part.is_file():
                        part.unlink()
                    self._send_json(200, {"deleted": True, "model_id": model_id})
                    return

                if path == "/api/runner/load":
                    model_id = body.get("model_id", "")
                    ctx = body.get("ctx")
                    rec = resolve_model_record(
                        model_id, state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                    )
                    info = state.runner.load_model(
                        rec,
                        state.hw,
                        ctx_override=int(ctx) if ctx else None,
                        use_lora=bool(body.get("use_lora", False)),
                        spec_mode=str(body.get("spec_mode", "auto")),
                    )
                    self._send_json(200, info)
                    return

                if path == "/api/runner/unload":
                    self._send_json(200, state.runner.unload())
                    return

                if path == "/api/bench/start":
                    if state.runner.busy:
                        self._send_json(409, {"error": "Engine is currently busy with another benchmark or request."})
                        return
                    model_id = body.get("model_id", "")
                    rec = resolve_model_record(
                        model_id, state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                    )
                    preset = body.get("preset", "standard")
                    suites = body.get("suites") or ["speed", "long_context", "quality"]
                    custom_prompts = body.get("custom_prompts") or []
                    ctx_override = int(body["ctx_override"]) if body.get("ctx_override") else None
                    use_lora = bool(body.get("use_lora", False))
                    spec_mode = str(body.get("spec_mode", "auto"))
                    auto_unload = bool(body.get("auto_unload", True))

                    job = state.start_job(
                        "benchmark",
                        {"model_id": model_id, "model_name": rec["name"], "preset": preset},
                        lambda j: run_benchmark_suite(
                            state.runner,
                            rec,
                            state.hw,
                            state.results_dir,
                            suites=suites,
                            preset=preset,
                            custom_prompts=custom_prompts,
                            ctx_override=ctx_override,
                            use_lora=use_lora,
                            spec_mode=spec_mode,
                            auto_unload=auto_unload,
                            progress_cb=j.emit,
                            cancel_event=j.cancel_event,
                        ),
                    )
                    self._send_json(200, {"job_id": job.id})
                    return

                if path.startswith("/api/jobs/") and path.endswith("/cancel"):
                    job_id = path.split("/")[3]
                    job = state.get_job(job_id)
                    if not job:
                        self._send_json(404, {"error": f"Unknown job {job_id}"})
                        return
                    job.cancel_event.set()
                    self._send_json(200, {"cancelled": True, "job_id": job_id})
                    return

                if path == "/api/chat/stream":
                    model_id = body.get("model_id", "")
                    messages = body.get("messages") or []
                    max_tokens = int(body.get("max_tokens") or 1024)
                    temperature = float(body.get("temperature", 0.6))
                    thinking = bool(body.get("thinking", True))
                    use_lora = bool(body.get("use_lora", False))
                    spec_mode = str(body.get("spec_mode", "auto"))
                    rec = resolve_model_record(
                        model_id, state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                    )

                    self._begin_sse()
                    try:
                        self._send_sse("status", {"phase": "loading", "model_id": model_id, "model_name": rec["name"]})
                        linfo = state.runner.load_model(rec, state.hw, use_lora=use_lora, spec_mode=spec_mode)
                        self._send_sse("loaded", linfo)
                        extra = None if thinking else {"chat_template_kwargs": {"enable_thinking": False}}
                        for ev in state.runner.chat_completion_stream(
                            messages=messages,
                            max_tokens=max_tokens,
                            temperature=temperature,
                            extra_body=extra,
                        ):
                            if not self._send_sse(ev["type"], ev):
                                break
                    except Exception as exc:
                        self._send_sse("error", {"error": str(exc)})
                    return

                if path == "/api/compare/stream":
                    model_a = body.get("model_a", "")
                    model_b = body.get("model_b", "")
                    prompt = (body.get("prompt") or "").strip()
                    max_tokens = int(body.get("max_tokens") or 768)
                    temp_a = float(body.get("temperature_a", 0.6))
                    temp_b = float(body.get("temperature_b", 0.6))
                    think_a = bool(body.get("thinking_a", True))
                    think_b = bool(body.get("thinking_b", True))
                    lora_a = bool(body.get("use_lora_a", False))
                    lora_b = bool(body.get("use_lora_b", False))
                    spec_a = str(body.get("spec_mode_a", "auto"))
                    spec_b = str(body.get("spec_mode_b", "auto"))
                    unload_after = bool(body.get("unload_after", False))

                    if not prompt:
                        self._send_json(400, {"error": "Prompt cannot be empty"})
                        return
                    rec_a = resolve_model_record(
                        model_a, state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                    )
                    rec_b = resolve_model_record(
                        model_b, state.models_dir, state.hw, root_dir=state.root_dir, extra_dirs=state.extra_model_dirs
                    )

                    self._begin_sse()
                    try:
                        for slot, rec, temp, think, use_l, sp_m in [
                            ("a", rec_a, temp_a, think_a, lora_a, spec_a),
                            ("b", rec_b, temp_b, think_b, lora_b, spec_b),
                        ]:
                            label = rec["name"] + (" [+LoRA]" if (use_l and rec.get("lora_resolved")) else "")
                            self._send_sse(
                                "slot_status",
                                {"slot": slot, "phase": "loading", "model_id": rec["id"], "model_name": label},
                            )
                            linfo = state.runner.load_model(rec, state.hw, use_lora=use_l, spec_mode=sp_m)
                            self._send_sse("slot_loaded", {"slot": slot, **linfo})
                            extra = None if think else {"chat_template_kwargs": {"enable_thinking": False}}
                            for ev in state.runner.chat_completion_stream(
                                messages=[{"role": "user", "content": prompt}],
                                max_tokens=max_tokens,
                                temperature=temp,
                                extra_body=extra,
                            ):
                                if not self._send_sse(f"slot_{ev['type']}", {"slot": slot, **ev}):
                                    return
                        if unload_after:
                            state.runner.unload()
                        self._send_sse("compare_done", {"ok": True})
                    except Exception as exc:
                        self._send_sse("error", {"error": str(exc)})
                    return

                self._send_json(404, {"error": f"Unknown endpoint: {path}"})
            except PermissionError as exc:
                self._send_json(403, {"error": str(exc), "security_block": True})
            except FileNotFoundError as exc:
                self._send_json(404, {"error": str(exc)})
            except (KeyError, ValueError) as exc:
                self._send_json(400, {"error": str(exc)})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def do_DELETE(self) -> None:
            if not self._authorized():
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/results/"):
                run_id = os.path.basename(path.split("/api/results/", 1)[1])
                fpath = (state.results_dir / f"{run_id}.json").resolve()
                if fpath.parent != state.results_dir.resolve() or not fpath.is_file():
                    self._send_json(404, {"error": f"Run not found: {run_id}"})
                    return
                fpath.unlink()
                self._send_json(200, {"deleted": True, "run_id": run_id})
                return
            self._send_json(404, {"error": "Not found"})

    return PlaybookHandler


class PlaybookHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_http_server(
    root_dir: Path,
    host: str = "127.0.0.1",
    port: int = 8090,
    llama_port: int = 8091,
    idle_unload_s: int = 600,
    extra_model_dirs: list[Path] | None = None,
    token: str | None = None,
) -> tuple[PlaybookHTTPServer, PlaybookState]:
    state = PlaybookState(
        root_dir, llama_port=llama_port, idle_unload_s=idle_unload_s, extra_model_dirs=extra_model_dirs, token=token
    )
    handler = make_handler(state)
    srv = PlaybookHTTPServer((host, port), handler)
    return srv, state
