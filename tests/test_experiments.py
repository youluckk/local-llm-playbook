import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.catalog import VERIFIED_CATALOG  # noqa: E402
from core.experiments import PowerMeter, publish_experiment  # noqa: E402


def energy(*ids: str, speed: float = 50.0, gpu: str = "Carte A") -> dict:
    return {"experiment": "energy", "date": "2026-12-27", "engine": "llama.cpp b1", "hardware": {"gpu": gpu}, "tokens": 500, "saved_path": "/x",
            "models": [{"id": i, "gen_tok_s": speed} for i in ids]}


class ExperimentsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "content/raw").mkdir(parents=True)
        (self.root / "scripts").mkdir()
        shutil.copy(ROOT / "scripts/check_content.py", self.root / "scripts")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_energy_integration(self) -> None:
        m = PowerMeter()
        m.samples = [(t / 10, 100.0 if t < 50 else 200.0) for t in range(101)]
        got = m.between(0, 10)
        self.assertAlmostEqual(got["avg_w"], 150, delta=1)
        self.assertAlmostEqual(got["wh"], 150 * 10 / 3600, delta=0.01)
        self.assertEqual(m.between(50, 60), {"avg_w": None, "wh": None})

    def test_new_model_is_added_and_an_old_one_replaced(self) -> None:
        publish_experiment(self.root, energy("a", "b"))
        path = publish_experiment(self.root, energy("b", "c", speed=80))
        d = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual([(m["id"], m["gen_tok_s"]) for m in d["models"]], [("a", 50), ("b", 80), ("c", 80)])
        self.assertTrue(all(m["date"] and m["engine"] for m in d["models"]))
        self.assertNotIn("saved_path", d)

    def test_another_pc_or_private_data_is_refused(self) -> None:
        publish_experiment(self.root, energy("a"))
        with self.assertRaises(ValueError):
            publish_experiment(self.root, energy("b", gpu="Carte B"))
        with self.assertRaises(ValueError):
            publish_experiment(self.root, energy("/" + "home/quelquun/x.gguf"))

    def test_no_model_blocks_automatic_memory_fitting(self) -> None:
        # « -ot » empêche llama.cpp de répartir le modèle : Qwen4 ne se chargeait plus.
        for m in VERIFIED_CATALOG:
            self.assertNotIn("-ot", m.get("extra_engine_args") or [])


if __name__ == "__main__":
    unittest.main()
