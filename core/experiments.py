"""Petites expériences reproductibles : vitesse, énergie, part du modèle sur la carte, température.

Chaque expérience écrit un fichier results/exp_*.json avec ses réglages, pour être refaite à l'identique.
"""

from __future__ import annotations

import json
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable

from core.benchmarks import engine_label, public_args
from core.catalog import resolve_model_record
from core.hardware import query_live_telemetry
from core.runner import EngineRunner

STORY = "Raconte la journée d'un boulanger, du réveil à la fermeture, avec beaucoup de détails."
NAME = "Invente un nom pour un café tenu par des chats. Réponds seulement avec le nom."
NO_THINK = {"chat_template_kwargs": {"enable_thinking": False}}


def _say(text: str) -> None:
    print(text, flush=True)


class PowerMeter:
    """Puissance de la carte NVIDIA, relevée plusieurs fois par seconde. Sans carte NVIDIA, tout vaut None."""

    def __init__(self) -> None:
        self.samples: list[tuple[float, float]] = []
        self._proc: subprocess.Popen[str] | None = None

    def __enter__(self) -> "PowerMeter":
        try:
            self._proc = subprocess.Popen(
                ["nvidia-smi", "--query-gpu=power.draw.instant", "--format=csv,noheader,nounits", "-i", "0", "-lms", "100"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError:
            return self
        threading.Thread(target=self._read, daemon=True).start()
        return self

    def _read(self) -> None:
        assert self._proc and self._proc.stdout
        for line in self._proc.stdout:
            try:
                self.samples.append((time.perf_counter(), float(line)))
            except ValueError:
                continue

    def __exit__(self, *_: object) -> None:
        if self._proc:
            self._proc.terminate()
            self._proc.wait()

    def between(self, t0: float, t1: float) -> dict[str, float | None]:
        """Puissance moyenne et énergie sur l'intervalle, par la méthode des trapèzes."""
        s = [x for x in self.samples if t0 <= x[0] <= t1]
        if len(s) < 3:
            return {"avg_w": None, "wh": None}
        joules = sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(s, s[1:]))
        avg = joules / (s[-1][0] - s[0][0])
        return {"avg_w": round(avg, 1), "wh": round(avg * (t1 - t0) / 3600, 4)}


PUBLISHED = {"energy": "experience-energie.json", "offload": "experience-carte.json", "temperature": "experience-temperature.json"}


def publish_experiment(root: Path, res: dict[str, Any]) -> Path:
    """Met le résultat dans content/raw/, lu par la page Mesures. Un modèle déjà présent est remplacé, les autres restent."""
    from core.publish import _private_rules

    path = root / "content" / "raw" / PUBLISHED[res["experiment"]]
    new = {k: v for k, v in res.items() if k != "saved_path"}
    if res["experiment"] == "energy":
        rows = [{**m, "date": res["date"], "engine": res["engine"]} for m in new["models"]]
        if path.is_file():
            old = json.loads(path.read_text(encoding="utf-8"))
            if old["hardware"] != new["hardware"] or old["tokens"] != new["tokens"]:
                raise ValueError("The published file comes from another PC or another number of tokens: the rows would not be comparable.")
            ids = {m["id"] for m in rows}
            rows = [m for m in old["models"] if m["id"] not in ids] + rows
        new["models"] = rows
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    for rx, what in _private_rules(root):
        if rx.search(text):
            raise ValueError(f"Refused: the result contains private data ({what}).")
    path.write_text(text, encoding="utf-8")
    return path


def _save(root: Path, kind: str, hw: dict[str, Any], body: dict[str, Any], stamp: str | None = None) -> dict[str, Any]:
    out = {
        "experiment": kind, "date": time.strftime("%Y-%m-%d"), "engine": engine_label(root),
        "hardware": {"gpu": hw["gpu"]["name"], "vram_total_mib": hw["gpu"]["vram_total_mib"], "cpu": hw["cpu"]["model"], "ram_total_mib": hw["ram"]["total_mib"]},
        **body,
    }
    path = root / "results" / f"exp_{kind}_{stamp or time.strftime('%Y%m%d_%H%M%S')}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {**out, "saved_path": str(path)}


def energy(root: Path, hw: dict[str, Any], models: list[str], tokens: int = 500, runs: int = 3, port: int = 8191,
           say: Callable[[str], None] = _say) -> dict[str, Any]:
    """Le même travail pour chaque modèle : écrire `tokens` tokens, `runs` fois, réflexion coupée."""
    rows: list[dict[str, Any]] = []
    stamp = time.strftime("%Y%m%d_%H%M%S")
    res: dict[str, Any] = {}
    with PowerMeter() as meter:
        for mid in models:
            time.sleep(3)
            t = time.perf_counter()
            idle = meter.between(t - 2.5, t)["avg_w"]
            rec = resolve_model_record(mid, root / "models", hw, root_dir=root)
            runner = EngineRunner(root, port=port, idle_unload_s=0)
            try:
                info = runner.load_model(rec, hw)
                runner.chat_completion([{"role": "user", "content": STORY}], max_tokens=128, temperature=0.7, extra_body=NO_THINK)
                done = []
                for _ in range(runs):
                    t0 = time.perf_counter()
                    o = runner.chat_completion([{"role": "user", "content": STORY}], max_tokens=tokens, temperature=0.7, extra_body={**NO_THINK, "ignore_eos": True})
                    p = meter.between(t0, time.perf_counter())
                    done.append({"tokens": o["completion_tokens"], "seconds": o["wall_s"], "gen_tok_s": o["gen_tok_s"], **p})
                tel = query_live_telemetry(hw)
            except (RuntimeError, OSError) as exc:  # un modèle qui ne se charge pas n'annule pas les autres
                say(f"{rec['name']}: failed ({str(exc).splitlines()[0][:120]})")
                continue
            finally:
                runner.shutdown()
            n = len(done)
            mean = lambda k: None if any(d[k] is None for d in done) else sum(d[k] for d in done) / n  # noqa: E731
            wh, tok = mean("wh"), sum(d["tokens"] for d in done) / n
            row = {
                "model": rec["name"], "id": mid, "load_s": info["load_s"], "launch_args": public_args(info["plan"]["args"]), "idle_w": idle, "runs": done,
                "gen_tok_s": round(mean("gen_tok_s"), 1), "seconds": round(mean("seconds"), 1), "avg_w": None if wh is None else round(mean("avg_w"), 1),
                "wh_per_1000_tokens": None if wh is None else round(wh * 1000 / tok, 3), "vram_mib": tel.get("vram_used_mib"), "ram_used_mib": tel.get("ram_used_mib"),
            }
            rows.append(row)
            res = _save(root, "energy", hw, {"prompt": STORY, "tokens": tokens, "thinking": False, "models": rows}, stamp)
            say(f"{rec['name']}: {row['gen_tok_s']} tok/s, {row['seconds']} s, {row['avg_w']} W, {row['wh_per_1000_tokens']} Wh/1000 tokens")
    if not res:
        raise RuntimeError("No model could be measured.")
    return res


def _raw_server(root: Path, model_path: str, args: list[str], port: int) -> EngineRunner:
    """Lance llama-server avec des réglages imposés, sans le plan automatique du labo."""
    runner = EngineRunner(root, port=port, idle_unload_s=0)
    from core.installer import detect_llama_server
    import os
    engine = detect_llama_server(root)
    if not engine["installed"]:
        raise FileNotFoundError("llama-server is not installed. Run `python3 playbook.py setup`.")
    lib = str(Path(engine["path"]).parent)
    env = {**os.environ, "LLAMA_API_KEY": runner._api_key, "LD_LIBRARY_PATH": lib, "DYLD_LIBRARY_PATH": lib}
    runner._proc = subprocess.Popen([engine["path"], "-m", model_path, *args, "--host", "127.0.0.1", "--port", str(port)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    runner._wait_health(runner._proc, timeout_s=120)
    return runner


def offload(root: Path, hw: dict[str, Any], model: str, layers: int, steps: int = 5, tokens: int = 128, port: int = 8191,
            say: Callable[[str], None] = _say) -> dict[str, Any]:
    """Même modèle, de plus en plus de couches sur la carte graphique."""
    rec = resolve_model_record(model, root / "models", hw, root_dir=root)
    threads = str(hw["cpu"]["physical_cores"])
    points = []
    for i in range(steps):
        n = round(layers * i / (steps - 1))
        args = ["-ngl", "99" if n == layers else str(n), "-c", "4096", "-np", "1", "-fa", "on", "--jinja", "-t", threads]
        runner = _raw_server(root, rec["local_path"], args, port)
        try:
            ask = lambda k: runner.chat_completion([{"role": "user", "content": STORY}], max_tokens=k, temperature=0.7, extra_body={**NO_THINK, "ignore_eos": True})  # noqa: E731
            ask(16)
            o = ask(tokens)
            tel = query_live_telemetry(hw)
        finally:
            runner.shutdown()
        points.append({"gpu_layers": n, "share_pct": round(100 * n / layers), "gen_tok_s": o["gen_tok_s"], "vram_mib": tel.get("vram_used_mib"), "launch_args": args})
        say(f"{points[-1]['share_pct']} % on GPU: {o['gen_tok_s']} tok/s, {tel.get('vram_used_mib')} MiB")
    return _save(root, "offload", hw, {"model": rec["name"], "layers": layers, "tokens": tokens, "prompt": STORY, "points": points})


def temperature(root: Path, hw: dict[str, Any], model: str, tries: int = 50, port: int = 8191,
                say: Callable[[str], None] = _say) -> dict[str, Any]:
    """La même demande posée plusieurs fois à chaque température : combien de réponses différentes ?"""
    rec = resolve_model_record(model, root / "models", hw, root_dir=root)
    runner = EngineRunner(root, port=port, idle_unload_s=0)
    points = []
    try:
        info = runner.load_model(rec, hw)
        for temp in (0.0, 0.4, 0.8, 1.2, 1.6):
            got = [runner.chat_completion([{"role": "user", "content": NAME}], max_tokens=40, temperature=temp, extra_body=NO_THINK)["content"].strip() for _ in range(tries)]
            keys = {re.sub(r"[^\w]+", " ", g.lower()).strip() for g in got}
            points.append({"temperature": temp, "tries": tries, "distinct": len(keys), "answers": got})
            say(f"temperature {temp}: {len(keys)} different answers out of {tries}")
    finally:
        runner.shutdown()
    return _save(root, "temperature", hw, {"model": rec["name"], "launch_args": public_args(info["plan"]["args"]), "prompt": NAME, "points": points})
