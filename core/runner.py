"""Managed llama-server process controller with auto-unload, OOM diagnostics, and streaming OpenAI client."""

from __future__ import annotations

import http.client
import json
import os
import secrets
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterator

from core.hardware import compute_safe_launch_plan, query_live_telemetry
from core.installer import detect_llama_server

OOM_PATTERNS = (
    "out of memory",
    "failed to allocate",
    "cuda error",
    "cudamalloc failed",
    "metal_buffer_alloc",
    "insufficient memory",
)


class EngineRunner:
    """Controls a single isolated llama-server process for testing, A/B chat, and benchmarks."""

    def __init__(self, root_dir: Path, port: int = 8091, idle_unload_s: int = 600) -> None:
        self.root_dir = root_dir
        self.port = port
        self.idle_unload_s = max(0, int(idle_unload_s))
        self.base_url = f"http://127.0.0.1:{port}"
        # llama-server accepte par défaut les requêtes de n'importe quel site web : cette clé les bloque.
        self._api_key = secrets.token_urlsafe(24)

        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._log_path = Path(tempfile.gettempdir()) / f"local_llm_playbook_llama_{port}.log"
        self._log_file = None

        self.active_model_id: str | None = None
        self.active_model_name: str | None = None
        self.active_ctx: int | None = None
        self.active_signature: tuple[Any, ...] | None = None
        self.active_features: list[str] = []
        self.active_cmd: list[str] = []
        self.last_load_s: float | None = None
        self.last_activity = time.monotonic()
        self.busy = False
        self._stop_event = threading.Event()

        if self.idle_unload_s > 0:
            self._watchdog = threading.Thread(target=self._idle_loop, daemon=True)
            self._watchdog.start()

    def _idle_loop(self) -> None:
        interval = min(15.0, max(2.0, self.idle_unload_s / 4.0))
        while not self._stop_event.wait(interval):
            if not self.busy and self.active_model_id and (time.monotonic() - self.last_activity) >= self.idle_unload_s:
                self.unload()

    def _stop_proc_unlocked(self) -> None:
        if self._proc is not None:
            if self._proc.poll() is None:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
                    self._proc.wait(timeout=4)
            self._proc = None
            time.sleep(0.5)
        if self._log_file is not None:
            try:
                self._log_file.close()
            except Exception:
                pass
            self._log_file = None
        self.active_model_id = None
        self.active_model_name = None
        self.active_ctx = None
        self.active_signature = None
        self.active_features = []
        self.active_cmd = []

    def unload(self) -> dict[str, Any]:
        with self._lock:
            prev = self.active_model_id
            self._stop_proc_unlocked()
            return {"unloaded": prev, "telemetry": query_live_telemetry()}

    def shutdown(self) -> None:
        self._stop_event.set()
        self.unload()

    def read_recent_logs(self, max_chars: int = 2000) -> str:
        if not self._log_path.is_file():
            return ""
        try:
            txt = self._log_path.read_text(encoding="utf-8", errors="replace")
            return txt[-max_chars:]
        except OSError:
            return ""

    def _detect_oom_in_logs(self) -> bool:
        tail = self.read_recent_logs(3000).lower()
        return any(p in tail for p in OOM_PATTERNS)

    def _wait_health(self, proc: subprocess.Popen, timeout_s: int = 180) -> None:
        deadline = time.time() + timeout_s
        url = f"{self.base_url}/health"
        while time.time() < deadline:
            if proc.poll() is not None:
                tail = self.read_recent_logs(1200)
                oom = self._detect_oom_in_logs()
                prefix = "OOM_ERROR: Not enough GPU VRAM or RAM to load this model/context." if oom else f"llama-server exited early (code {proc.returncode})."
                raise RuntimeError(f"{prefix}\n{tail[-700:]}")
            try:
                with urllib.request.urlopen(url, timeout=1.5) as resp:
                    if resp.status == 200:
                        return
            except Exception:
                time.sleep(0.25)
        raise TimeoutError(f"llama-server did not become healthy within {timeout_s}s.")

    def load_model(
        self,
        model_record: dict[str, Any],
        hw: dict[str, Any],
        ctx_override: int | None = None,
        use_lora: bool = False,
        lora_scale: float | None = None,
        spec_mode: str = "auto",
        timeout_s: int = 180,
    ) -> dict[str, Any]:
        """Start (or reuse) llama-server for a verified model_record with optional LoRA and speculative decoding."""
        engine = detect_llama_server(self.root_dir)
        if not engine["installed"]:
            raise FileNotFoundError(
                "llama-server is not installed yet. Run Setup in Step 1 or `python3 playbook.py setup`."
            )

        lora_rec = model_record.get("lora_resolved") if use_lora else None
        lora_path = lora_rec["local_path"] if lora_rec else None
        eff_lora_scale = float(lora_scale if lora_scale is not None else (lora_rec.get("default_scale", 1.0) if lora_rec else 1.0))

        drafter_rec = model_record.get("drafter_resolved")
        eff_spec = spec_mode
        if eff_spec == "auto":
            if drafter_rec:
                eff_spec = "draft"
            else:
                eff_spec = model_record.get("default_spec_mode", "none")
        draft_path = drafter_rec["local_path"] if (eff_spec == "draft" and drafter_rec) else None
        if eff_spec == "draft" and not draft_path:
            eff_spec = "none"

        plan = compute_safe_launch_plan(
            hw,
            size_bytes=model_record["size_bytes"],
            native_ctx=model_record.get("native_ctx") or 32768,
            is_moe=bool(model_record.get("is_moe")),
            architecture=model_record.get("architecture") or "",
            requested_ctx=ctx_override,
            lora_path=lora_path,
            lora_scale=eff_lora_scale,
            spec_mode=eff_spec,
            draft_path=draft_path,
            extra_engine_args=model_record.get("extra_engine_args"),
        )
        target_ctx = plan["active_ctx"]
        sig = (model_record["id"], target_ctx, lora_path, eff_lora_scale if lora_path else None, eff_spec, draft_path)

        with self._lock:
            self.last_activity = time.monotonic()
            if (
                self.active_signature == sig
                and self._proc is not None
                and self._proc.poll() is None
            ):
                return {
                    "model_id": self.active_model_id,
                    "model_name": self.active_model_name,
                    "ctx": self.active_ctx,
                    "active_features": list(self.active_features),
                    "load_s": 0.0,
                    "reused": True,
                    "plan": plan,
                    "telemetry": query_live_telemetry(hw),
                }

            self._stop_proc_unlocked()

            binary = Path(engine["path"])
            cmd = [
                str(binary),
                "-m",
                model_record["local_path"],
                *plan["args"],
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
            ]
            env = dict(os.environ)
            env["LLAMA_API_KEY"] = self._api_key
            lib_dir = str(binary.parent)
            env["LD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('LD_LIBRARY_PATH', '')}".rstrip(":")
            env["DYLD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('DYLD_LIBRARY_PATH', '')}".rstrip(":")

            self._log_file = open(self._log_path, "wb")
            t0 = time.perf_counter()
            self._proc = subprocess.Popen(cmd, stdout=self._log_file, stderr=subprocess.STDOUT, env=env)
            try:
                self._wait_health(self._proc, timeout_s=timeout_s)
            except Exception:
                self._stop_proc_unlocked()
                raise

            load_s = round(time.perf_counter() - t0, 2)
            self.active_model_id = model_record["id"]
            self.active_model_name = model_record["name"]
            self.active_ctx = target_ctx
            self.active_signature = sig
            self.active_features = list(plan.get("active_features") or [])
            self.active_cmd = cmd
            self.last_load_s = load_s
            self.last_activity = time.monotonic()
            return {
                "model_id": self.active_model_id,
                "model_name": self.active_model_name,
                "ctx": self.active_ctx,
                "active_features": list(self.active_features),
                "load_s": load_s,
                "reused": False,
                "plan": plan,
                "telemetry": query_live_telemetry(hw),
            }

    def status(self, hw: dict[str, Any] | None = None) -> dict[str, Any]:
        alive = self._proc is not None and self._proc.poll() is None
        if not alive and self.active_model_id is not None:
            self.active_model_id = None
            self.active_model_name = None
            self.active_ctx = None
        return {
            "running": alive,
            "active_model_id": self.active_model_id if alive else None,
            "active_model_name": self.active_model_name if alive else None,
            "active_ctx": self.active_ctx if alive else None,
            "last_load_s": self.last_load_s,
            "busy": self.busy,
            "idle_seconds": round(time.monotonic() - self.last_activity, 1),
            "idle_unload_s": self.idle_unload_s,
            "telemetry": query_live_telemetry(hw),
        }

    def _headers(self) -> dict[str, str]:
        return {"Content-Type": "application/json", "Authorization": f"Bearer {self._api_key}"}

    def chat_completion(
        self,
        messages: list[dict[str, Any]],
        max_tokens: int = 512,
        temperature: float = 0.6,
        top_p: float = 0.95,
        extra_body: dict[str, Any] | None = None,
        timeout_s: int = 300,
    ) -> dict[str, Any]:
        """Run a non-streaming chat completion and return rich timing + telemetry stats."""
        self.last_activity = time.monotonic()
        payload: dict[str, Any] = {
            "model": self.active_model_id or "local",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stream": False,
            "cache_prompt": False,
        }
        if extra_body:
            payload.update(extra_body)

        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"HTTP {err.code}: {detail}") from err
        except Exception as exc:
            if self._proc is not None and self._proc.poll() is not None:
                oom = self._detect_oom_in_logs()
                prefix = "OOM_ERROR" if oom else "SERVER_CRASH"
                raise RuntimeError(f"{prefix}: llama-server stopped during inference ({exc})") from exc
            raise
        wall_s = round(time.perf_counter() - t0, 2)
        self.last_activity = time.monotonic()

        timings = data.get("timings") or {}
        usage = data.get("usage") or {}
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        content = msg.get("content") or ""
        reasoning = msg.get("reasoning_content") or ""

        prompt_tokens = int(timings.get("prompt_n") or usage.get("prompt_tokens") or 0)
        comp_tokens = int(timings.get("predicted_n") or usage.get("completion_tokens") or 0)
        prompt_ms = float(timings.get("prompt_ms") or 0.0)
        pred_ms = float(timings.get("predicted_ms") or 0.0)
        prompt_tok_s = round(float(timings.get("prompt_per_second") or ((prompt_tokens / (prompt_ms / 1000.0)) if prompt_ms > 0 else 0.0)), 1)
        gen_tok_s = round(float(timings.get("predicted_per_second") or ((comp_tokens / (pred_ms / 1000.0)) if pred_ms > 0 else (comp_tokens / max(0.01, wall_s)))), 1)

        return {
            "wall_s": wall_s,
            "ttft_s": round(prompt_ms / 1000.0, 2) if prompt_ms > 0 else None,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": comp_tokens,
            "prompt_tok_s": prompt_tok_s,
            "gen_tok_s": gen_tok_s,
            "finish_reason": choice.get("finish_reason"),
            "content": content,
            "reasoning": reasoning,
            "telemetry": query_live_telemetry(),
        }

    def chat_completion_stream(
        self,
        messages: list[dict[str, Any]],
        max_tokens: int = 1024,
        temperature: float = 0.6,
        top_p: float = 0.95,
        extra_body: dict[str, Any] | None = None,
        timeout_s: int = 300,
    ) -> Iterator[dict[str, Any]]:
        """Stream OpenAI SSE tokens from llama-server with live tok/s and final timings."""
        self.last_activity = time.monotonic()
        payload: dict[str, Any] = {
            "model": self.active_model_id or "local",
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stream": True,
            "timings_per_token": False,
        }
        if extra_body:
            payload.update(extra_body)

        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout_s)
        t0 = time.perf_counter()
        first_token_t: float | None = None
        token_chunks = 0
        final_timings: dict[str, Any] = {}
        full_content = []
        full_reasoning = []

        try:
            body_bytes = json.dumps(payload).encode("utf-8")
            conn.request("POST", "/v1/chat/completions", body=body_bytes, headers=self._headers())
            resp = conn.getresponse()
            if resp.status != 200:
                err_txt = resp.read().decode("utf-8", errors="replace")[:500]
                raise RuntimeError(f"HTTP {resp.status}: {err_txt}")

            while True:
                raw_line = resp.readline()
                if not raw_line:
                    break
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                if chunk.get("timings"):
                    final_timings = chunk["timings"]

                choices = chunk.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                d_content = delta.get("content") or ""
                d_reason = delta.get("reasoning_content") or ""
                if d_content or d_reason:
                    now = time.perf_counter()
                    if first_token_t is None:
                        first_token_t = now
                    token_chunks += 1
                    if d_content:
                        full_content.append(d_content)
                    if d_reason:
                        full_reasoning.append(d_reason)
                    gen_elapsed = max(0.05, now - first_token_t)
                    yield {
                        "type": "delta",
                        "content": d_content,
                        "reasoning": d_reason,
                        "tokens_so_far": token_chunks,
                        "live_tok_s": round(token_chunks / gen_elapsed, 1),
                        "elapsed_s": round(now - t0, 2),
                    }
        finally:
            conn.close()
            self.last_activity = time.monotonic()

        wall_s = round(time.perf_counter() - t0, 2)
        ttft_s = round((first_token_t - t0), 2) if first_token_t else wall_s
        comp_n = int(final_timings.get("predicted_n") or token_chunks)
        prompt_n = int(final_timings.get("prompt_n") or 0)
        prompt_tok_s = round(float(final_timings.get("prompt_per_second") or 0.0), 1)
        gen_tok_s = round(
            float(
                final_timings.get("predicted_per_second")
                or (comp_n / max(0.05, wall_s - ttft_s))
            ),
            1,
        )
        yield {
            "type": "done",
            "wall_s": wall_s,
            "ttft_s": ttft_s,
            "prompt_tokens": prompt_n,
            "completion_tokens": comp_n,
            "prompt_tok_s": prompt_tok_s,
            "gen_tok_s": gen_tok_s,
            "content": "".join(full_content),
            "reasoning": "".join(full_reasoning),
            "telemetry": query_live_telemetry(),
        }
