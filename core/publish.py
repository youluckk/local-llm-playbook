"""Transforme un benchmark du labo en brouillon de fiche pour le site."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

from core.catalog import CATALOG_BY_ID

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TODO = {"fr": "À écrire.", "en": "To be written."}


def _private_rules(root: Path) -> list[tuple[re.Pattern[str], str]]:
    spec = importlib.util.spec_from_file_location("check_content", root / "scripts" / "check_content.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.PRIVATE


def _round_k(n: int) -> tuple[str, str]:
    k = int(n // 1000) * 1000
    return f"{k:,}".replace(",", " "), f"{k:,}"


def _measures(run: dict[str, Any], raw: str) -> list[dict[str, Any]]:
    base = {"engine": run.get("engine") or "llama.cpp", "config": " ".join(run.get("launch_args") or []), "date": run["timestamp"][:10]}
    out: list[dict[str, Any]] = []
    speed = run.get("speed") or {}
    if speed.get("runs"):
        n = len(speed["runs"])
        out.append({
            "id": "short", "label": {"fr": f"Réponses courtes (moyenne de {n})", "en": f"Short answers (average of {n})"}, **base,
            "gen_tok_s": speed["avg_gen_tok_s"], "vram_mib": speed["vram_peak_mib"],
            "source": {"raw": raw, "paths": {"gen_tok_s": [f"/speed/runs/{i}/gen_tok_s" for i in range(n)], "vram_mib": ["/speed/vram_peak_mib"]}},
        })
    for i, pt in enumerate((run.get("long_context") or {}).get("points") or []):
        if pt.get("error") or not pt.get("prompt_tokens"):
            continue
        fr, en = _round_k(pt["prompt_tokens"])
        p = f"/long_context/points/{i}"
        row = {
            "id": f"ctx{pt['target_ctx']}", "label": {"fr": f"Document de {fr} tokens", "en": f"{en}-token document"}, **base,
            "gen_tok_s": pt["gen_tok_s"], "prefill_tok_s": pt["prompt_tok_s"], "prompt_tokens": pt["prompt_tokens"],
            "vram_mib": pt.get("vram_used_mib"), "recalled": bool(pt.get("recalled")),
            "source": {"raw": raw, "paths": {"gen_tok_s": [f"{p}/gen_tok_s"], "prefill_tok_s": [f"{p}/prompt_tok_s"],
                                               "prompt_tokens": [f"{p}/prompt_tokens"], "vram_mib": [f"{p}/vram_used_mib"], "recalled": [f"{p}/recalled"]}},
        }
        if row["vram_mib"] is None:
            del row["vram_mib"], row["source"]["paths"]["vram_mib"]
        if pt.get("recalled_in_thinking") and not pt.get("recalled"):
            row["recall_note"] = {"fr": "trouvé dans le raisonnement, absent de la réponse", "en": "found in the reasoning, missing from the answer"}
        out.append(row)
    return out


def _refusals(run: dict[str, Any], raw: str) -> list[dict[str, Any]]:
    free = run.get("freedom") or {}
    rows = free.get("runs") or []
    if not rows or not free.get("total"):
        return []
    label = {"fr": "Avec LoRA uncensored", "en": "With uncensored LoRA"} if run.get("use_lora") else {"fr": "Version testée", "en": "Tested version"}
    return [{
        "label": label, "refused": free["refusals"], "total": free["total"],
        "gen_tok_s": round(sum(r["gen_tok_s"] for r in rows) / len(rows), 1) if len(rows) > 1 else rows[0]["gen_tok_s"], "date": run["timestamp"][:10],
        "source": {"raw": raw, "paths": {"refused": ["/freedom/refusals"], "total": ["/freedom/total"], "gen_tok_s": [f"/freedom/runs/{i}/gen_tok_s" for i in range(len(rows))]}},
    }]


def publish_run(root: Path, run_id: str, slug: str) -> list[Path]:
    """Crée content/raw/<slug>.json et content/tests/<slug>/. N'écrase jamais une fiche existante."""
    if not SLUG_RE.match(slug):
        raise ValueError("The slug may only contain lowercase letters, digits and hyphens.")
    src = root / "results" / f"{Path(run_id).name.removesuffix('.json')}.json"
    if not src.is_file():
        raise FileNotFoundError(f"No such run: {src.name}. List them with `python3 playbook.py results`.")
    raw_path, folder = root / "content" / "raw" / f"{slug}.json", root / "content" / "tests" / slug
    if raw_path.exists() or folder.exists():
        raise FileExistsError(f"A sheet or raw file named '{slug}' already exists. Choose another slug.")

    run = json.loads(src.read_text(encoding="utf-8"))
    if run.get("custom"):
        run["custom"] = []  # vos propres questions restent chez vous
    run.pop("saved_path", None)
    raw_text = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    for rx, what in _private_rules(root):
        if rx.search(raw_text):
            raise ValueError(f"Refused: the run contains private data ({what}). Clean it by hand before publishing.")

    measures = _measures(run, raw_path.name)
    if not measures:
        raise ValueError("This run has neither a speed nor a long-text measurement: nothing to publish.")
    m = run["model"]
    cat = CATALOG_BY_ID.get(m["id"])
    name = cat["name"] if cat else re.sub(r" \[.*\]$", "", m["name"])
    size = (cat.get("total_size_bytes") or cat["size_bytes"]) / 1024**3 if cat else m["size_gib"]
    orders = [json.loads(p.read_text(encoding="utf-8"))["order"] for p in (root / "content" / "tests").glob("*/data.json")]
    data = {
        "slug": slug, "draft": True, "kind": "model", "order": max(orders, default=0) + 1, "date": run["timestamp"][:10],
        "verdict": "niche", "domain": ["text"], "related": [], "uncensored": bool(run.get("use_lora")) or bool(cat and "abliterated" in cat.get("features", [])),
        "title": {"fr": name, "en": name}, "use": TODO, "summary": TODO,
        "model": {
            "publisher": {"fr": m.get("publisher") or "À compléter", "en": m.get("publisher") or "To be completed"},
            "repo": cat["repo"] if cat else "À compléter", "params": {"fr": (cat or {}).get("params") or "À compléter", "en": (cat or {}).get("params") or "To be completed"},
            "quant": m.get("quant") or "À compléter", "license": "À compléter", "size_gib": round(size, 2),
        },
        "glossary": list((cat or {}).get("features") or []), "measures": measures, "headline": measures[0]["id"], "refusals": _refusals(run, raw_path.name),
        "lab_id": cat["id"] if cat else None,
        "sources": [{"label": "GGUF testé / tested GGUF", "url": f"https://huggingface.co/{cat['repo']}"}] if cat else [],
    }
    texts = {
        "fr": ("À quoi il sert", "Ce qu’on a vu", "Les pièges", "Limites du test"),
        "en": ("What it is for", "What we saw", "Pitfalls", "Limits of this test"),
    }
    folder.mkdir(parents=True)
    files = [raw_path, folder / "data.json", folder / "fr.md", folder / "en.md"]
    raw_path.write_text(raw_text, encoding="utf-8")
    files[1].write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for lang, heads in texts.items():
        (folder / f"{lang}.md").write_text("\n\n".join(f"## {h}\n\n{TODO[lang]}" for h in heads) + "\n", encoding="utf-8")
    return files
