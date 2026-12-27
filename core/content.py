"""Contenu partagé avec le site : glossaire et mesures publiées."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONTENT = Path(__file__).resolve().parent.parent / "content"
MACHINE = "RTX 4070 SUPER, Ryzen 9 7900X"


def load_glossary() -> dict[str, dict[str, Any]]:
    try:
        return json.loads((CONTENT / "glossary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def load_site_measures() -> list[dict[str, Any]]:
    """Une ligne par modèle testé sur le site, mesurée avec llama.cpp : le seul moteur que le labo lance."""
    out = []
    for p in sorted((CONTENT / "tests").glob("*/data.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows = [m for m in d.get("measures", []) if m["engine"].startswith("llama.cpp") and m.get("gen_tok_s")]
        if d.get("draft") or d.get("kind") != "model" or not rows:
            continue
        best = next((m for m in rows if m["id"] == d.get("headline")), rows[0])
        recalled = [m.get("prompt_tokens") or 0 for m in rows if m.get("recalled")]
        out.append({
            "slug": d["slug"], "order": d["order"], "lab_id": d.get("lab_id"), "title": d["title"], "machine": MACHINE,
            "engine": best["engine"], "date": best["date"], "gen_tok_s": best["gen_tok_s"], "vram_mib": best.get("vram_mib"),
            "longest_recalled": max(recalled, default=0) or None,
        })
    return sorted(out, key=lambda r: r["order"])
