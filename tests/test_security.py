import http.client
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import benchmarks, sandbox, security  # noqa: E402
from core.server import create_http_server  # noqa: E402

TOKEN = "jeton-de-test-0123456789"


class AccessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        for name in ("web", "data"):
            (root / name).symlink_to(ROOT / name)
        (root / "results").mkdir()
        cls.root = root
        cls.srv, cls.state = create_http_server(root, port=0, llama_port=0, idle_unload_s=0, token=TOKEN)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.state.runner.shutdown()
        cls.tmp.cleanup()

    def ask(self, path="/api/results", method="GET", body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            c.request(method, path, body=body, headers={k.replace("_", "-"): v for k, v in headers.items()})
            r = c.getresponse()
            return r.status, r.read().decode(), r.headers
        finally:
            c.close()

    @property
    def cookie(self) -> str:
        return f"{security.cookie_name(self.port)}={TOKEN}"

    def test_everything_is_refused_without_the_key(self) -> None:
        for method, path in (("GET", "/"), ("GET", "/app.js"), ("GET", "/api/health"), ("GET", "/api/overview"), ("GET", "/api/results"),
                             ("GET", "/api/jobs/x/stream"), ("POST", "/api/models/delete"), ("POST", "/api/chat/stream"), ("DELETE", "/api/results/x")):
            self.assertEqual(self.ask(path, method, "{}" if method == "POST" else None)[0], 401, path)

    def test_refused_delete_leaves_the_file(self) -> None:
        run = self.root / "results" / "run_x.json"
        run.write_text("{}")
        self.assertEqual(self.ask("/api/results/run_x", "DELETE")[0], 401)
        self.assertEqual(self.ask("/api/results/run_x", "DELETE", Cookie=self.cookie, Origin="https://evil.example")[0], 403)
        self.assertTrue(run.is_file())
        self.assertEqual(self.ask("/api/results/run_x", "DELETE", Cookie=self.cookie)[0], 200)
        self.assertFalse(run.exists())

    def test_link_sets_a_cookie_and_hides_the_key(self) -> None:
        status, _, h = self.ask(f"/?token={TOKEN}")
        self.assertEqual((status, h["Location"]), (303, "/"))
        self.assertIn("HttpOnly", h["Set-Cookie"])
        self.assertIn("SameSite=Lax", h["Set-Cookie"])
        self.assertEqual(self.ask("/", Cookie=h["Set-Cookie"].split(";")[0])[0], 200)

    def test_wrong_keys(self) -> None:
        self.assertEqual(self.ask("/?token=faux")[0], 401)
        self.assertEqual(self.ask(f"/api/results?token={TOKEN}")[0], 401)  # le lien n'ouvre que l'accueil
        self.assertEqual(self.ask(Authorization="Bearer faux")[0], 401)
        self.assertEqual(self.ask(Authorization="Bearer \u00e9")[0], 401)
        self.assertEqual(self.ask(Cookie=f"playbook_1={TOKEN}")[0], 401)
        self.assertEqual(self.ask(Authorization=f"Bearer {TOKEN}")[0], 200)

    def test_other_websites_are_refused_even_with_the_cookie(self) -> None:
        me = f"http://127.0.0.1:{self.port}"
        self.assertEqual(self.ask(Cookie=self.cookie, Origin=me)[0], 200)
        for origin in ("https://evil.example", "null", "http://127.0.0.1:1", me + ".evil.example"):
            self.assertEqual(self.ask("/api/runner/unload", "POST", "{}", Cookie=self.cookie, Origin=origin)[0], 403, origin)
        for site in ("cross-site", "same-site"):
            self.assertEqual(self.ask(Cookie=self.cookie, Sec_Fetch_Site=site)[0], 403, site)
        self.assertEqual(self.ask("/", Cookie=self.cookie, Sec_Fetch_Site="cross-site")[0], 200)  # simple lien vers l'accueil

    def test_dns_rebinding_is_refused(self) -> None:
        self.assertEqual(self.ask(Cookie=self.cookie, Host=f"evil.example:{self.port}")[0], 403)
        self.assertEqual(self.ask(Cookie=self.cookie, Host="localhost:9999")[0], 200)  # tunnel SSH sur un autre port

    def test_page_cannot_be_framed(self) -> None:
        self.assertEqual(self.ask("/", Cookie=self.cookie)[2]["X-Frame-Options"], "DENY")


class RulesTest(unittest.TestCase):
    def test_hosts(self) -> None:
        with mock.patch.object(socket, "gethostname", return_value="monpc"), mock.patch.dict(os.environ, {security.HOSTS_ENV: "labo.example"}):
            for ok in ("127.0.0.1:1", "[::1]:1", "192.0.2.7", "LOCALHOST", "monpc:1", "monpc.local", "monpc.tail1.ts.net", "labo.example"):
                self.assertTrue(security.host_allowed(ok), ok)
            for bad in (None, "", "evil.example", "monpc.evil.example", "autre.ts.net", "127.0.0.1.evil.example", "[::1"):
                self.assertFalse(security.host_allowed(bad), bad)

    def test_token(self) -> None:
        with mock.patch.dict(os.environ, {security.TOKEN_ENV: ""}):
            self.assertNotEqual(security.session_token(), security.session_token())
        for bad in ("court", "x" * 20 + ";", "é" * 20):
            with mock.patch.dict(os.environ, {security.TOKEN_ENV: bad}), self.assertRaises(ValueError):
                security.session_token()

    def test_engine_key_is_private_to_each_runner(self) -> None:
        from core.runner import EngineRunner
        a, b = EngineRunner(ROOT, port=0), EngineRunner(ROOT, port=0)
        self.assertNotEqual(a._headers()["Authorization"], b._headers()["Authorization"])


class SandboxTest(unittest.TestCase):
    def run_code(self, code: str, timeout: float = 4.0):
        if not sandbox.available():
            self.skipTest("bubblewrap indisponible sur ce PC")
        return sandbox.run_python(code, timeout)

    def test_no_personal_files_network_or_environment(self) -> None:
        with mock.patch.dict(os.environ, {"SECRET_DE_TEST": "x"}):
            r = self.run_code(f"import os; print(os.path.exists({str(ROOT)!r}), 'SECRET_DE_TEST' in os.environ)")
        self.assertEqual(r["stdout"].strip(), "False False")
        with socket.create_server(("127.0.0.1", 0)) as s:
            r = self.run_code(f"import socket; socket.create_connection(('127.0.0.1', {s.getsockname()[1]}), 1)")
        self.assertIn("refused", r["stderr"])

    def test_limits(self) -> None:
        self.assertIn("MemoryError", self.run_code("x = bytearray(3 << 30)")["stderr"])
        self.assertIn("Timed out", self.run_code("while True: pass", 0.5)["stderr"])
        self.assertLessEqual(len(self.run_code("while True: print('x' * 1000)")["stdout"]), sandbox.MAX_OUTPUT)
        self.assertIn("Read-only", self.run_code("open('/usr/x', 'w')")["stderr"])

    def test_without_sandbox_nothing_runs(self) -> None:
        with mock.patch.object(benchmarks, "run_python", return_value=None):
            ev = benchmarks.evaluate_python_code("print(1)", "")
        self.assertTrue(ev["skipped"])
        self.assertIsNone(ev["passed"])
        with mock.patch.object(sandbox.shutil, "which", return_value=None), mock.patch.object(subprocess, "run") as run:
            self.assertIsNone(sandbox._run("print(1)", 1))
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
