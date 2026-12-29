#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["transcribe-cpp==0.6.0", "transcribe-cpp-native-cu12", "numpy", "soundfile", "soxr", "pyarrow", "rapidfuzz"]
# [tool.uv.sources]  # la version CUDA n'est publiée que sur GitHub
# transcribe-cpp-native-cu12 = { url = "https://github.com/handy-computer/transcribe.cpp/releases/download/v0.6.0/transcribe_cpp_native_cu12-0.6.0-py3-none-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl" }
# ///
"""Compare des modèles de transcription en français, avec le même moteur (transcribe.cpp) et les mêmes enregistrements.

  uv run scripts/mesure_voix.py erreurs <modele.gguf> --fleurs <dossier> --vox <test.parquet>
  uv run scripts/mesure_voix.py vitesse <modele.gguf> --fleurs <dossier> --backend cuda|cpu
  uv run scripts/mesure_voix.py silence <modele.gguf>

`--fleurs` : dossier contenant test.tsv et test/*.wav (google/fleurs, data/fr_fr). `--vox` : test français de facebook/voxpopuli, en parquet.
Chaque commande écrit results/voix_<mesure>_<modele>[_<backend>].json. Les erreurs ne dépendent pas de la vitesse :
elles peuvent se calculer en parallèle. La vitesse se mesure seule, sans rien d'autre sur le PC.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import statistics
import subprocess
import time
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
ENGINE = "transcribe.cpp v0.6.0"
RATE = 16000


def norm(text: str) -> list[str]:
    """Minuscules, sans ponctuation ; l'apostrophe et le trait d'union séparent les mots. Accents et chiffres restent tels quels."""
    text = unicodedata.normalize("NFKC", text.lower())
    return re.sub(r"[^\w]+|_", " ", text).split()


def load(src) -> np.ndarray:
    audio, rate = sf.read(src, dtype="float32", always_2d=True)
    audio = audio.mean(axis=1)
    if rate != RATE:
        import soxr
        audio = soxr.resample(audio, rate, RATE)
    return np.ascontiguousarray(audio, dtype=np.float32)


def fleurs(folder: Path) -> list[dict]:
    rows = []
    for line in (folder / "test.tsv").read_text(encoding="utf-8").splitlines():
        c = line.split("\t")
        rows.append({"id": c[0], "file": c[1], "ref": c[2], "pcm": load(folder / "test" / c[1])})
    return rows


def voxpopuli(path: Path, step: int) -> list[dict]:
    """Un extrait sur `step`, transcriptions vérifiées par des humains seulement."""
    import pyarrow.parquet as pq
    rows = []
    for r in pq.read_table(path).to_pylist()[::step]:
        if r["is_gold_transcript"] and r["raw_text"].strip():
            rows.append({"id": r["speaker_id"], "file": r["audio_id"], "ref": r["raw_text"], "pcm": load(io.BytesIO(r["audio"]["bytes"]))})
    return rows


def score(rows: list[dict], hyps: list[str]) -> dict:
    """Taux d'erreur sur les mots (WER) du corpus entier : mots faux, oubliés ou ajoutés, sur le nombre de mots attendus."""
    from rapidfuzz.distance import Levenshtein
    out, total = [], {"replace": 0, "delete": 0, "insert": 0}
    for r, h in zip(rows, hyps):
        ref, hyp = norm(r["ref"]), norm(h)
        ops = [o.tag for o in Levenshtein.editops(ref, hyp)]
        for o in ops:
            total[o] += 1
        out.append({"id": r["id"], "file": r["file"], "ref": r["ref"], "hyp": h, "words": len(ref), "errors": len(ops)})
    words, errors = sum(o["words"] for o in out), sum(o["errors"] for o in out)
    return {"clips": len(out), "audio_s": round(sum(len(r["pcm"]) for r in rows) / RATE, 1), "words": words, "errors": errors,
            "wer_pct": round(100 * errors / words, 2), "wrong": total["replace"], "missing": total["delete"], "added": total["insert"],
            "perfect": sum(o["errors"] == 0 for o in out), "rows": out}


def vram() -> int | None:
    try:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"], capture_output=True, text=True, check=True).stdout)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["erreurs", "vitesse", "silence"])
    ap.add_argument("model", type=Path)
    ap.add_argument("--fleurs", type=Path)
    ap.add_argument("--vox", type=Path)
    ap.add_argument("--backend", default="cuda", choices=["cuda", "cpu", "vulkan"])
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--style", default="default", choices=["default", "verbatim", "clean"], help="clean : sans les « euh » ni les répétitions, si le modèle le permet")
    ap.add_argument("--limit", type=int, help="premiers extraits seulement, pour un essai")
    a = ap.parse_args()
    # La version CUDA du moteur a un code processeur générique. La version standard, celle des applications, choisit le code adapté au processeur.
    os.environ["TRANSCRIBE_NATIVE_PROVIDER"] = "cu12" if a.backend == "cuda" else "default"
    import transcribe_cpp
    out = {"what": a.what, "model": a.model.name, "engine": ENGINE, "backend": a.backend, "language": "fr", "style": a.style, "date": time.strftime("%Y-%m-%d")}

    before = vram()
    t0 = time.perf_counter()
    model = transcribe_cpp.Model(str(a.model), backend=a.backend)
    kw = {"n_threads": a.threads} if a.backend == "cpu" else {}
    if kw:
        out["threads"] = a.threads
    session = model.session(**kw)
    out["load_s"] = round(time.perf_counter() - t0, 2)
    out["device"] = str(getattr(model.device, "description", "") or getattr(model.device, "name", ""))

    def hear(pcm: np.ndarray, lang: str | None = "fr") -> str:
        try:
            return session.run(pcm, language=lang, transcript_style=a.style).text.strip()
        except transcribe_cpp.OutputTruncated as exc:  # le modèle se répète jusqu'à la limite : c'est un résultat, pas une panne
            part = getattr(exc, "partial_result", None)
            return f"[coupé] {part.text.strip() if part else ''}"

    if a.what == "erreurs":
        for name, rows in (("fleurs", fleurs(a.fleurs) if a.fleurs else []), ("voxpopuli", voxpopuli(a.vox, 3) if a.vox else [])):
            rows = rows[:a.limit]
            if rows:
                out[name] = score(rows, [hear(r["pcm"]) for r in rows])
                print(a.model.name, name, {k: v for k, v in out[name].items() if k != "rows"}, flush=True)
    elif a.what == "vitesse":
        rows = fleurs(a.fleurs)
        hear(rows[0]["pcm"])  # échauffement, non compté
        gap = np.zeros(RATE // 2, dtype=np.float32)
        long, n = [], 0
        for r in rows[::7]:  # des phrases et des voix différentes, jusqu'à trois minutes
            long += [r["pcm"], gap]
            n += len(r["pcm"]) + len(gap)
            if n >= 180 * RATE:
                break
        short = next(r["pcm"] for r in rows if 9.5 <= len(r["pcm"]) / RATE <= 10.5)
        out["cases"] = []
        for name, pcm in (("phrase", short), ("trois_minutes", np.concatenate(long))):
            times, text = [], ""
            for _ in range(a.runs):
                t0 = time.perf_counter()
                text = hear(pcm)
                times.append(round(time.perf_counter() - t0, 3))
            med = statistics.median(times)
            out["cases"].append({"case": name, "audio_s": round(len(pcm) / RATE, 1), "seconds": times, "median_s": med, "median_ms": round(med * 1000, 1),
                                 "times_real_time": round(len(pcm) / RATE / med, 1), "chars": len(text), "text": text})
            print(a.model.name, a.backend, {k: v for k, v in out["cases"][-1].items() if k != "text"}, flush=True)
        after = vram()
        out["vram_mib"] = None if a.backend == "cpu" or before is None or after is None else after - before
        print("vram", out["vram_mib"], "load", out["load_s"])
    else:
        rng = np.random.default_rng(0)
        out["cases"] = []
        for seconds in (3, 10, 30, 60):
            for kind, level in (("silence", 0.0), ("souffle", 0.002), ("souffle fort", 0.02)):
                pcm = (rng.standard_normal(seconds * RATE) * level).astype(np.float32)
                out["cases"].append({"kind": kind, "seconds": seconds, "text": hear(pcm)})
        for c in out["cases"]:
            print(a.model.name, c, flush=True)

    tag = f"_{a.backend}" if a.what == "vitesse" else "" if a.style == "default" else f"_{a.style}"
    path = ROOT / "results" / f"voix_{a.what}_{a.model.stem}{tag}.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
