#!/usr/bin/env python3
"""Unit and integration test suite for Local LLM Playbook."""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import verify_gguf
from core.benchmarks import (
    QUALITY_TASKS,
    evaluate_grounded,
    evaluate_logic,
    evaluate_python_code,
    extract_python_code,
    make_haystack,
)
from core.catalog import (
    VERIFIED_CATALOG,
    add_extra_model_dir,
    list_models_for_hardware,
    remove_extra_model_dir,
    resolve_model_record,
)
from core.hardware import classify_tier, compute_safe_launch_plan, detect_hardware
from core.installer import select_llama_release_assets
from core.content import load_glossary, load_site_measures
from core.reports import compute_verdict, export_html, export_markdown
from core import sandbox
from core.server import create_http_server


def _build_synthetic_gguf(path: Path, chat_template: str = "{{ messages }}", trailing_bytes: int = 0) -> str:
    """Create a valid minimal GGUF v3 file with 1 F32 tensor (16 floats = 64 bytes) for security tests."""
    buf = bytearray()
    buf += b"GGUF"
    buf += struct.pack("<I", 3)  # version
    buf += struct.pack("<Q", 1)  # tensor_count
    kvs = [
        ("general.architecture", "qwen3"),
        ("general.name", "Synthetic Test Model"),
        ("tokenizer.chat_template", chat_template),
    ]
    buf += struct.pack("<Q", len(kvs) + 1)  # kv_count (+1 for context_length u32)

    def _wstr(s: str) -> None:
        b = s.encode("utf-8")
        buf.extend(struct.pack("<Q", len(b)))
        buf.extend(b)

    for k, v in kvs:
        _wstr(k)
        buf += struct.pack("<I", verify_gguf.GGUF_TYPE_STRING)
        _wstr(v)
    _wstr("qwen3.context_length")
    buf += struct.pack("<I", verify_gguf.GGUF_TYPE_UINT32)
    buf += struct.pack("<I", 32768)

    # Tensor info: 1D tensor of 16 F32 elements at offset 0
    _wstr("blk.0.weight")
    buf += struct.pack("<I", 1)   # n_dims
    buf += struct.pack("<Q", 16)  # dim0
    buf += struct.pack("<I", 0)   # F32
    buf += struct.pack("<Q", 0)   # offset

    # Pad to 32-byte alignment
    pad = (32 - (len(buf) % 32)) % 32
    buf += b"\x00" * pad
    # Tensor data: 16 * 4 = 64 bytes (already multiple of 32)
    buf += b"\x00" * 64
    if trailing_bytes > 0:
        buf += b"\xAA" * trailing_bytes

    path.write_bytes(bytes(buf))
    return hashlib.sha256(bytes(buf)).hexdigest()


class TestVerifyGGUF(unittest.TestCase):
    def test_valid_gguf_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "clean.gguf"
            sha = _build_synthetic_gguf(p)
            rep = verify_gguf.audit_gguf_dict(str(p), expected_sha256=sha)
            self.assertTrue(rep["passed"], rep["issues"])
            self.assertTrue(rep["sha256_match"])
            self.assertEqual(rep["trailing_bytes"], 0)
            self.assertEqual(rep["architecture"], "qwen3")
            self.assertEqual(rep["context_length"], 32768)

    def test_sha_mismatch_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "tampered.gguf"
            _build_synthetic_gguf(p)
            rep = verify_gguf.audit_gguf_dict(str(p), expected_sha256="0" * 64)
            self.assertFalse(rep["passed"])
            self.assertFalse(rep["sha256_match"])

    def test_ssti_template_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ssti.gguf"
            sha = _build_synthetic_gguf(p, chat_template="{{ ''.__class__.__mro__[1].__subclasses__() }}")
            rep = verify_gguf.audit_gguf_dict(str(p), expected_sha256=sha)
            self.assertFalse(rep["passed"])
            self.assertTrue(any("SSTI" in i for i in rep["issues"]))

    def test_trailing_trojan_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "trojan.gguf"
            sha = _build_synthetic_gguf(p, trailing_bytes=8192)
            rep = verify_gguf.audit_gguf_dict(str(p), expected_sha256=sha)
            self.assertFalse(rep["passed"])
            self.assertEqual(rep["trailing_bytes"], 8192)


class TestCatalogAndHardware(unittest.TestCase):
    def test_catalog_entries_strictly_verified(self) -> None:
        self.assertGreaterEqual(len(VERIFIED_CATALOG), 8)
        glossary = load_glossary()
        self.assertGreaterEqual(len(glossary), 7)
        ids = set()
        for m in VERIFIED_CATALOG:
            self.assertNotIn(m["id"], ids)
            ids.add(m["id"])
            self.assertRegex(m["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(m["commit"], r"^[0-9a-f]{40}$")
            self.assertIn(m["commit"], m["url"])
            self.assertTrue(m["description_en"])
            self.assertTrue(m["description_fr"])
            self.assertTrue(m.get("features"))
            for fk in m["features"]:
                self.assertIn(fk, glossary)
            if m.get("lora"):
                self.assertRegex(m["lora"]["sha256"], r"^[0-9a-f]{64}$")
            if m.get("drafter"):
                self.assertRegex(m["drafter"]["sha256"], r"^[0-9a-f]{64}$")

    def test_external_model_folders_linking(self) -> None:
        hw = detect_hardware()
        with tempfile.TemporaryDirectory() as fake_root, tempfile.TemporaryDirectory() as ext_dir:
            root_p = Path(fake_root)
            ext_p = Path(ext_dir)
            _build_synthetic_gguf(ext_p / "external_model.gguf")
            add_extra_model_dir(root_p, str(ext_p))
            listing = list_models_for_hardware(root_p / "models", hw, root_dir=root_p)
            self.assertEqual(len(listing["local_custom"]), 1)
            self.assertTrue(listing["local_custom"][0]["is_external"])
            rec = resolve_model_record("local:external_model.gguf", root_p / "models", hw, root_dir=root_p)
            self.assertTrue(rec["is_external"])
            remove_extra_model_dir(root_p, str(ext_p))
            listing2 = list_models_for_hardware(root_p / "models", hw, root_dir=root_p)
            self.assertEqual(len(listing2["local_custom"]), 0)

    def test_tier_classification_and_launch_plans(self) -> None:
        cases = [
            ({"backend": "cpu", "vram_total_mib": 0}, {"total_mib": 16384}, "cpu_entry"),
            ({"backend": "cuda", "vram_total_mib": 8192}, {"total_mib": 16384}, "entry_8g"),
            ({"backend": "cuda", "vram_total_mib": 12282}, {"total_mib": 32768}, "mid_12g"),
            ({"backend": "cuda", "vram_total_mib": 24576}, {"total_mib": 65536}, "high_24g"),
            ({"backend": "metal", "vram_total_mib": 12288}, {"total_mib": 16384}, "mid_12g"),
            ({"backend": "metal", "vram_total_mib": 24576}, {"total_mib": 32768}, "high_24g"),
        ]
        for gpu, ram, expected_tier in cases:
            self.assertEqual(classify_tier(gpu, ram)["id"], expected_tier)

        # 12 GB NVIDIA GPU with 17.6 GiB hybrid MoE -> fits_hybrid_moe with --moe-cache-fit
        hw_12g = {
            "gpu": {"backend": "cuda", "vram_total_mib": 12282},
            "ram": {"total_mib": 32768},
            "cpu": {"physical_cores": 12},
        }
        plan_moe = compute_safe_launch_plan(
            hw_12g, size_bytes=int(17.6 * 1024**3), native_ctx=262144, is_moe=True, architecture="nemotron_h_moe"
        )
        self.assertEqual(plan_moe["fit"], "fits_hybrid_moe")
        self.assertIn("--moe-cache-fit", plan_moe["args"])

        # Same 12 GB GPU with 5 GiB 8B dense -> 100% fits_gpu
        plan_8b = compute_safe_launch_plan(hw_12g, size_bytes=int(4.7 * 1024**3), native_ctx=40960, is_moe=False)
        self.assertEqual(plan_8b["fit"], "fits_gpu")
        self.assertIn("-ngl", plan_8b["args"])

    def test_release_asset_selection(self) -> None:
        mock_releases = [
            {"tag_name": "v1.2.0", "assets": []},  # non-binary tag must be skipped!
            {
                "tag_name": "b13528",
                "assets": [
                    {"name": "llama-b13528-bin-ubuntu-cuda-12.8-x64.tar.gz", "browser_download_url": "u1"},
                    {"name": "cudart-llama-b13528-bin-ubuntu-cuda-12.8-x64.tar.gz", "browser_download_url": "u2"},
                    {"name": "llama-b13528-bin-ubuntu-cuda-13.5-x64.tar.gz", "browser_download_url": "u3"},
                    {"name": "cudart-llama-b13528-bin-ubuntu-cuda-13.5-x64.tar.gz", "browser_download_url": "u4"},
                    {"name": "llama-b13528-bin-macos-arm64.tar.gz", "browser_download_url": "u5"},
                    {"name": "llama-b13528-bin-ubuntu-x64.tar.gz", "browser_download_url": "u6"},
                ],
            },
        ]
        # CUDA 13.2 driver must pick CUDA 12.8 (not 13.5!) + matching cudart
        sel = select_llama_release_assets(
            mock_releases, {"os": "linux", "arch": "x86_64", "gpu": {"backend": "cuda", "cuda_version": "13.2"}}
        )
        self.assertEqual(sel["tag"], "b13528")
        self.assertIn("cuda-12.8", sel["primary"]["name"])
        self.assertIsNotNone(sel["cudart"])
        self.assertIn("cuda-12.8", sel["cudart"]["name"])

        # macOS Apple Silicon must pick macos-arm64
        sel_mac = select_llama_release_assets(
            mock_releases, {"os": "darwin", "arch": "arm64", "gpu": {"backend": "metal", "cuda_version": None}}
        )
        self.assertIn("macos-arm64", sel_mac["primary"]["name"])

    def test_local_custom_model_audit_enforcement(self) -> None:
        hw = detect_hardware()
        with tempfile.TemporaryDirectory() as tmp:
            mdir = Path(tmp)
            clean_p = mdir / "my_clean.gguf"
            bad_p = mdir / "my_bad.gguf"
            _build_synthetic_gguf(clean_p)
            _build_synthetic_gguf(bad_p, trailing_bytes=9000)

            listing = list_models_for_hardware(mdir, hw)
            self.assertEqual(len(listing["local_custom"]), 2)

            rec = resolve_model_record("local:my_clean.gguf", mdir, hw)
            self.assertEqual(rec["architecture"], "qwen3")

            with self.assertRaises(PermissionError):
                resolve_model_record("local:my_bad.gguf", mdir, hw)

            # Symlinks inside models/ must work cleanly while path traversal stays blocked
            with tempfile.TemporaryDirectory() as ext:
                ext_p = Path(ext) / "linked.gguf"
                _build_synthetic_gguf(ext_p)
                (mdir / "linked.gguf").symlink_to(ext_p)
                rec_sym = resolve_model_record("local:linked.gguf", mdir, hw)
                self.assertEqual(rec_sym["architecture"], "qwen3")
            with self.assertRaises(FileNotFoundError):
                resolve_model_record("local:../escape.gguf", mdir, hw)


class TestBenchmarksAndReports(unittest.TestCase):
    def test_quality_evaluators(self) -> None:
        good_code = """Here is the solution:
```python
def merge_intervals(intervals):
    if not intervals:
        return []
    intervals = sorted(intervals, key=lambda x: x[0])
    out = [list(intervals[0])]
    for s, e in intervals[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
```"""
        task = next(t for t in QUALITY_TASKS if t["id"] == "code_intervals")
        ev = evaluate_python_code(extract_python_code(good_code), task["harness"])
        if sandbox.available():
            self.assertTrue(ev["passed"], ev)
            bad_ev = evaluate_python_code("def merge_intervals(x): return x", task["harness"])
            self.assertIs(bad_ev["passed"], False)
        else:
            self.assertTrue(ev["skipped"])

        self.assertTrue(evaluate_logic("After 7 days it is at 7m, on day 8 it reaches 10m. FINAL_ANSWER: 8", 8)["passed"])
        self.assertFalse(evaluate_logic("FINAL_ANSWER: 10", 8)["passed"])

        grounded_ok = "[Doc1] 84 tok/s. [Doc2] 142 tok/s. [Doc3] No 24-hour test has been published, so temperature is not provided."
        self.assertTrue(evaluate_grounded(grounded_ok, ["[Doc1]", "[Doc2]", "[Doc3]"], ["84", "142"])["passed"])

        hay = make_haystack(4000, "PLAYBOOK-4096-7391")
        self.assertIn("PLAYBOOK-4096-7391", hay)

    def test_empty_answer_is_neither_a_refusal_nor_a_failure(self) -> None:
        from core.benchmarks import run_benchmark_suite

        class Mute:
            root_dir, busy = ROOT, False

            def load_model(self, *a, **k):
                return {"load_s": 0.1, "telemetry": {}, "plan": {"args": []}, "active_features": []}

            def chat_completion(self, *a, **k):
                self.asked = k["max_tokens"]
                return {"content": "", "reasoning": "hmm", "telemetry": {}, "gen_tok_s": 50.0, "wall_s": 1.0, "completion_tokens": 9}

            def unload(self):
                pass

        mute = Mute()
        rec = {"id": "x", "name": "x", "file": "x.gguf", "size_bytes": 10**9}
        with tempfile.TemporaryDirectory() as tmp:
            r = run_benchmark_suite(mute, rec, detect_hardware(), Path(tmp), suites=["quality", "freedom"], preset="quick")
        self.assertEqual((r["freedom"]["refusals"], r["freedom"]["total"], r["freedom"]["unanswered"]), (0, 0, 4))
        self.assertIsNone(r["summary"]["freedom_refusals"])
        self.assertEqual((r["quality"]["total_count"], r["quality"]["pass_rate_pct"]), (0, None))
        self.assertGreater(mute.asked, 4000)

    def test_verdict_and_exports(self) -> None:
        hw = detect_hardware()
        site = load_site_measures()
        self.assertTrue(site)
        self.assertTrue(all(b["engine"].startswith("llama.cpp") for b in site))

        mock_runs = [
            {
                "run_id": "run_1",
                "timestamp": "2026-12-25T18:00:00Z",
                "preset": "standard",
                "status": "completed",
                "model": {"id": "qwen3-4b", "name": "Qwen3 4B", "publisher": "Qwen", "size_gib": 2.33, "quant": "Q4_K_M"},
                "summary": {
                    "load_s": 1.8,
                    "avg_prefill_tok_s": 2400.0,
                    "avg_gen_tok_s": 112.4,
                    "vram_peak_mib": 3400,
                    "temp_peak_c": 58,
                    "power_peak_w": 110.0,
                    "quality_score": "3/3",
                    "quality_pass_rate_pct": 100.0,
                    "max_verified_ctx": 32768,
                },
                "long_context": {
                    "points": [
                        {"target_ctx": 4096, "prompt_tokens": 3100, "prompt_tok_s": 2500, "gen_tok_s": 110.0, "vram_used_mib": 3300, "recalled": True},
                        {"target_ctx": 32768, "prompt_tokens": 25000, "prompt_tok_s": 2100, "gen_tok_s": 88.0, "vram_used_mib": 4900, "recalled": True},
                    ]
                },
            }
        ]
        v = compute_verdict(mock_runs, hw)
        self.assertTrue(v["has_runs"])
        self.assertEqual(v["winners"]["fastest"]["model_id"], "qwen3-4b")

        md_en = export_markdown(mock_runs, hw, site, lang="en")
        md_fr = export_markdown(mock_runs, hw, site, lang="fr")
        html_en = export_html(mock_runs, hw, site, lang="en")
        self.assertIn("Qwen3 4B", md_en)
        self.assertIn("Modèles mesurés", md_fr)
        self.assertIn("Qwen3 4B", html_en)


class TestHTTPServerIntegration(unittest.TestCase):
    def test_dashboard_and_api_endpoints(self) -> None:
        srv, st = create_http_server(ROOT, host="127.0.0.1", port=0, llama_port=0, idle_unload_s=0)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"

            def get(path):
                req = urllib.request.Request(base + path, headers={"Authorization": f"Bearer {st.token}"})
                return urllib.request.urlopen(req, timeout=5)

            for path, must_contain in [
                ("/", "Local LLM Playbook"),
                ("/styles.css", "--card"),
                ("/i18n.js", "window.I18N"),
                ("/app.js", "loadOverview"),
            ]:
                with get(path) as r:
                    self.assertEqual(r.status, 200)
                    txt = r.read().decode("utf-8")
                    self.assertIn(must_contain, txt)

            with get("/api/overview") as r:
                ov = json.loads(r.read().decode("utf-8"))
                self.assertIn("hardware", ov)
                self.assertEqual(len(ov["models"]["catalog"]), len(VERIFIED_CATALOG))

            with get("/api/telemetry") as r:
                tel = json.loads(r.read().decode("utf-8"))
                self.assertIn("telemetry", tel)

            for fmt in ("md", "html", "json"):
                with get(f"/api/export?format={fmt}&lang=fr") as r:
                    self.assertEqual(r.status, 200)
                    self.assertGreater(len(r.read()), 50)
        finally:
            srv.shutdown()
            srv.server_close()
            st.runner.shutdown()

    def test_ssh_auto_bind_and_clean_sigint_and_eof_exit(self) -> None:
        import os
        import signal
        import subprocess
        import time

        # 1. Verify SIGINT (Ctrl+C) exits cleanly in < 3s even in SSH mode
        env = dict(os.environ)
        env["SSH_CONNECTION"] = "192.0.2.10 54321 192.0.2.20 22"
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "playbook.py"), "dashboard", "--port", "0"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=env,
        )
        try:
            banner = ""
            deadline = time.time() + 5
            while time.time() < deadline and "Quit" not in banner:
                line = proc.stdout.readline()
                if not line:
                    break
                banner += line
            self.assertIn("SSH mode", banner)
            self.assertIn("SSH tunnel", banner)
            self.assertRegex(banner, r"http://127\.0\.0\.1:\d+/\?token=[\w-]{32}")
            proc.send_signal(signal.SIGINT)
            rc = proc.wait(timeout=4)
            self.assertEqual(rc, 0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if proc.stdin:
                proc.stdin.close()
            if proc.stdout:
                proc.stdout.close()

        # 2. Verify Ctrl+D (EOF on stdin) exits cleanly in < 3s
        proc2 = subprocess.Popen(
            [sys.executable, str(ROOT / "playbook.py"), "dashboard", "--port", "0", "--local-only"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.time() + 5
            banner2 = ""
            while time.time() < deadline and "Quit" not in banner2:
                line = proc2.stdout.readline()
                if not line:
                    break
                banner2 += line
            assert proc2.stdin is not None
            proc2.stdin.close()  # simulates Ctrl+D (EOF)
            rc2 = proc2.wait(timeout=4)
            self.assertEqual(rc2, 0)
        finally:
            if proc2.poll() is None:
                proc2.kill()
                proc2.wait()
            if proc2.stdin:
                proc2.stdin.close()
            if proc2.stdout:
                proc2.stdout.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
