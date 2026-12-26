#!/usr/bin/env python3
"""Contrôle content/ : chiffres face aux données brutes, FR et EN présents, aucune donnée personnelle."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
PRIVATE = [
    (re.compile(r"/(?:home|Users)/(?!you\b|user\b)\w+"), "chemin personnel"),
    (re.compile(r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])|192\.168|10\.\d{1,3})\.\d{1,3}\.?\d{0,3}\b"), "adresse IP privée"),
    (re.compile(r"\b[\w.+-]+@(?!example\.)[\w-]+\.(?:com|fr|net|org|io)\b"), "adresse e-mail"),
]
TEXT = {".json", ".md", ".astro", ".ts", ".js", ".mjs", ".css", ".html", ".py", ".yml", ".sh"}


def pointer(doc, path: str):
    for key in path.strip("/").split("/"):
        doc = doc[int(key)] if isinstance(doc, list) else doc[key]
    return doc


def check_values(where: str, row: dict, errors: list[str]) -> int:
    src = row.get("source") or {}
    if src.get("note"):
        return 0
    raw = CONTENT / "raw" / src.get("raw", "?")
    if not raw.is_file():
        errors.append(f"{where} : source absente ou introuvable")
        return 0
    doc = json.loads(raw.read_text(encoding="utf-8"))
    count = 0
    numbers = {k for k, v in row.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    for field in sorted(numbers - set(src["paths"])):
        errors.append(f"{where}.{field} : chiffre sans source")
    for field, paths in src["paths"].items():
        try:
            values = [pointer(doc, p) for p in paths]
        except (KeyError, IndexError, ValueError) as exc:
            errors.append(f"{where}.{field} : pointeur invalide ({exc})")
            continue
        expected = round(sum(values) / len(values), 1) if len(values) > 1 else values[0]
        if row.get(field) != expected:
            errors.append(f"{where}.{field} : {row.get(field)} publié, {expected} dans {raw.name}")
        count += 1
    return count


def bilingual(where: str, obj, errors: list[str]) -> None:
    if isinstance(obj, dict):
        if ("fr" in obj) != ("en" in obj) or ("fr" in obj and not (obj["fr"] and obj["en"])):
            errors.append(f"{where} : traduction manquante")
        for k, v in obj.items():
            bilingual(f"{where}.{k}", v, errors)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bilingual(f"{where}[{i}]", v, errors)


def scan_private(paths, errors: list[str]) -> None:
    for p in paths:
        if p.suffix not in TEXT or p == Path(__file__).resolve():
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for rx, label in PRIVATE:
                if rx.search(line):
                    errors.append(f"{p.relative_to(ROOT)}:{n} : {label}")


def main() -> int:
    errors: list[str] = []
    checked = 0
    slugs = {d.name for d in (CONTENT / "tests").iterdir() if d.is_dir()}
    glossary = json.loads((CONTENT / "glossary.json").read_text(encoding="utf-8"))
    watch = json.loads((CONTENT / "watch.json").read_text(encoding="utf-8"))
    bilingual("glossary", glossary, errors)
    bilingual("watch", watch, errors)
    for e in watch:
        if e["status"] not in ("to-test", "tested", "dismissed") or not e["url"].startswith("https://"):
            errors.append(f"watch : entrée invalide « {e['title']} »")
        if e["status"] == "tested" and e.get("slug") not in slugs:
            errors.append(f"watch : « {e['title']} » testé mais sans fiche")
    for slug in sorted(slugs):
        d = CONTENT / "tests" / slug
        data = json.loads((d / "data.json").read_text(encoding="utf-8"))
        bilingual(slug, data, errors)
        heads = []
        for lang in ("fr", "en"):
            f = d / f"{lang}.md"
            if not f.is_file():
                errors.append(f"{slug} : {lang}.md manquant")
                continue
            text = f.read_text(encoding="utf-8")
            heads.append(text.count("\n## ") + text.startswith("## "))
            for link in re.findall(r"\(test:([\w-]+)\)", text):
                if link not in slugs:
                    errors.append(f"{slug}/{lang}.md : lien vers une fiche inconnue ({link})")
        if len(set(heads)) > 1:
            errors.append(f"{slug} : sections différentes entre fr.md et en.md")
        for g in data["glossary"]:
            if g not in glossary:
                errors.append(f"{slug} : notion inconnue « {g} »")
        for kind in ("measures", "refusals"):
            for i, row in enumerate(data[kind]):
                checked += check_values(f"{slug}.{kind}[{i}]", row, errors)
        for g in data.get("gallery", []):
            if not (d / g["image"]).is_file():
                errors.append(f"{slug} : image absente {g['image']}")

    skip = {"node_modules", ".astro", ".git", "__pycache__", "results", "models", "bin"}
    scan_private((p for p in ROOT.rglob("*") if p.is_file() and not skip & set(p.relative_to(ROOT).parts)
                  and p.name != "playbook_config.json"), errors)

    for e in errors:
        print(f"ERREUR  {e}")
    print(f"{len(slugs)} fiches, {checked} chiffres comparés aux données brutes, {len(errors)} erreur(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
