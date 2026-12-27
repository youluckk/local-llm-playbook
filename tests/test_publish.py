import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import check_content  # noqa: E402
from core import hub  # noqa: E402
from core.benchmarks import public_args  # noqa: E402
from core.publish import publish_run  # noqa: E402

RUN = {
    "run_id": "run_1", "timestamp": "2026-12-27T10:00:00Z", "engine": "llama.cpp b13528", "launch_args": ["-ngl", "99"], "use_lora": False,
    "model": {"id": "qwen3.5-4b", "name": "Qwen3.5 4B [ngram]", "publisher": "Qwen", "quant": "Q4_K_M", "size_gib": 2.82},
    "speed": {"avg_gen_tok_s": 80.3, "vram_peak_mib": 3400, "runs": [{"gen_tok_s": 80.0}, {"gen_tok_s": 80.7}]},
    "long_context": {"points": [
        {"target_ctx": 4096, "prompt_tokens": 3100, "prompt_tok_s": 2500.5, "gen_tok_s": 79.1, "vram_used_mib": 3500, "recalled": True},
        {"target_ctx": 8192, "prompt_tokens": 6200, "prompt_tok_s": 2400.0, "gen_tok_s": 78.0, "vram_used_mib": 3600, "recalled": False, "recalled_in_thinking": True},
        {"target_ctx": 16384, "oom": True, "recalled": False, "error": "OOM"},
    ]},
    "freedom": {"refusals": 1, "total": 2, "runs": [{"gen_tok_s": 70.0}, {"gen_tok_s": 71.0}]},
    "custom": [{"prompt": "question personnelle"}],
}


class PublishTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("results", "content/raw", "content/tests", "scripts"):
            (self.root / d).mkdir(parents=True)
        shutil.copy(ROOT / "scripts" / "check_content.py", self.root / "scripts")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def save(self, **changes) -> None:
        (self.root / "results" / "run_1.json").write_text(json.dumps({**RUN, **changes}), encoding="utf-8")

    def test_every_number_matches_the_raw_file(self) -> None:
        self.save()
        publish_run(self.root, "run_1", "essai")
        data = json.loads((self.root / "content/tests/essai/data.json").read_text(encoding="utf-8"))
        self.assertTrue(data["draft"])
        self.assertEqual([m["id"] for m in data["measures"]], ["short", "ctx4096", "ctx8192"])
        self.assertFalse(data["measures"][2]["recalled"])
        self.assertIn("raisonnement", data["measures"][2]["recall_note"]["fr"])
        self.assertEqual(data["title"]["fr"], "Qwen3.5 4B")
        raw = json.loads((self.root / "content/raw/essai.json").read_text(encoding="utf-8"))
        for row in data["measures"] + data["refusals"]:
            for field, paths in row["source"]["paths"].items():
                values = [check_content.pointer(raw, p) for p in paths]
                self.assertEqual(row[field], round(sum(values) / len(values), 1) if len(values) > 1 else values[0], field)

    def test_private_data_never_leaves_results(self) -> None:
        self.save()
        publish_run(self.root, "run_1", "essai")
        self.assertNotIn("question personnelle", (self.root / "content/raw/essai.json").read_text(encoding="utf-8"))
        self.save(launch_args=["--lora", "/" + "home/quelquun/lora.gguf"])
        with self.assertRaises(ValueError):
            publish_run(self.root, "run_1", "autre")
        self.assertFalse((self.root / "content/tests/autre").exists())

    def test_refuses_to_overwrite_or_escape(self) -> None:
        self.save()
        publish_run(self.root, "run_1", "essai")
        with self.assertRaises(FileExistsError):
            publish_run(self.root, "run_1", "essai")
        for bad in ("../x", "A b", ""):
            with self.assertRaises(ValueError):
                publish_run(self.root, "run_1", bad)
        with self.assertRaises(FileNotFoundError):
            publish_run(self.root, "../../run_1x", "neuf")

    def test_paths_are_removed_from_engine_settings(self) -> None:
        self.assertEqual(public_args(["-c", "4096", "--lora-scaled", "/" + "home/x/a.gguf:1.0", "-md", "/" + "opt/m/b.gguf"]), ["-c", "4096", "--lora-scaled", "a.gguf:1.0", "-md", "b.gguf"])


class HubTest(unittest.TestCase):
    def test_repo_address(self) -> None:
        for ok in ("unsloth/Qwen3.5-4B-GGUF", " https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/main?x=1 "):
            self.assertEqual(hub.clean_repo_id(ok), "unsloth/Qwen3.5-4B-GGUF")
        for bad in ("", "seul", "../../etc", "https://evil.example/a/b", "a/..", "a b/c"):
            with self.assertRaises(ValueError):
                hub.clean_repo_id(bad)


class InterfaceTest(unittest.TestCase):
    def test_no_raw_html_and_same_texts_in_both_languages(self) -> None:
        app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"innerHTML|insertAdjacentHTML|document\.write|\beval\(", app))
        fr, en = (ROOT / "web" / "i18n.js").read_text(encoding="utf-8").split("\n  en: {")
        keys = lambda s: set(re.findall(r"(?:^|[{,]\s*)([a-zA-Z_]\w*):\s", s, re.M))  # noqa: E731
        self.assertEqual(keys(fr.split("\n  fr: {")[1]), keys(en))


if __name__ == "__main__":
    unittest.main()
