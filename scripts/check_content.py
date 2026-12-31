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
    (re.compile(r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])|192\.168|10\.\d{1,3})\.\d{1,3}\.\d{1,3}\b"), "adresse IP privée"),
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


README = {
    "fr": ("README.fr.md", "<!-- tests:début", "<!-- tests:fin -->", ["Modèle", "Taille", "Vitesse", "Moteur", "Plus long texte relu", "Avis"],
           {"keep": "On le garde", "niche": "Pour un usage précis", "skip": "On passe"}, ("Go", "tokens/s", "tokens", "ms par tri", "non mesuré", "sans objet")),
    "en": ("README.md", "<!-- tests:start", "<!-- tests:end -->", ["Model", "Size", "Speed", "Engine", "Longest text recalled", "Our take"],
           {"keep": "We keep it", "niche": "For a specific use", "skip": "We pass"}, ("GB", "tokens/s", "tokens", "ms per request", "not measured", "not applicable")),
}


def readme_table(lang: str, sheets: list[dict]) -> str:
    """Comparatif du README, construit depuis les fiches."""
    _, _, _, cols, verdicts, (gb, tok_s, tok, ms, none, na) = README[lang]

    def n(v: float, d: int = 0) -> str:
        s = f"{v:,.{d}f}"
        return s.replace(",", "\u00a0").replace(".", ",") if lang == "fr" else s

    rows = ["| " + " | ".join(cols) + " |", "|---|---:|---:|---|---:|---|"]
    for d in sorted(sheets, key=lambda d: d["order"]):
        if d["kind"] != "model" or d.get("draft"):
            continue
        h = next(m for m in d["measures"] if m["id"] == d["headline"])
        longest = max((m.get("prompt_tokens") or 0 for m in d["measures"] if m.get("recalled")), default=0)
        speed = f"{n(h['gen_tok_s'], 1)} {tok_s}" if h.get("gen_tok_s") else f"{n(h['audio_s'] / 60)} min audio : {n(h['latency_ms'] / 1000, 1)} s".replace(" :", " :" if lang == "fr" else ":") if h.get("audio_s") else f"{n(h['latency_ms'])} {ms}"
        rows.append(f"| {d['title'][lang]} | {n(d['model']['size_gib'], 1)} {gb} | {speed} | {h['engine']} | "
                    f"{n(longest) + ' ' + tok if longest else none if h.get('gen_tok_s') else na} | {verdicts[d['verdict']]} |")
    return "\n".join(rows)


def check_readme(sheets: list[dict], write: bool, errors: list[str]) -> None:
    for lang, (name, start, end, *_rest) in README.items():
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        i = text.index("\n", text.index(start)) + 1
        j = text.index(end)
        new = text[:i] + readme_table(lang, sheets) + "\n" + text[j:]
        if new == text:
            continue
        if write:
            path.write_text(new, encoding="utf-8")
        else:
            errors.append(f"{name} : comparatif périmé, lancer scripts/check_content.py --write")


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
    news = json.loads((CONTENT / "news.json").read_text(encoding="utf-8"))
    bilingual("news", news, errors)
    for e in news:
        if e["section"] not in ("models", "speed", "tools", "media", "research") or not e["url"].startswith("https://") or e["date"] > e["added"]:
            errors.append(f"news : entrée invalide « {e['title']['fr']} »")
    seen = [e["url"].rstrip("/") for e in news]
    errors += [f"news : doublon {u}" for u in sorted({u for u in seen if seen.count(u) > 1})]
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))["sources"]
    bilingual("sources", sources, errors)
    for s in sources:
        if s["channel"] == "x" and not s.get("proof"):
            errors.append(f"sources : compte X sans preuve d'identité « {s['name']['fr']} »")
    models = json.loads((CONTENT / "models.json").read_text(encoding="utf-8"))["models"]
    bilingual("models", models, errors)
    errors += [f"models : mesure sans fiche « {m['id']} »" for m in models if m.get("measure") and not m.get("test")]
    errors += [f"models : fiche inconnue « {m['test']} »" for m in models if m.get("test") and m["test"] not in slugs]
    urls = [s["url"] for s in sources]
    errors += [f"sources : doublon {u}" for u in sorted({u for u in urls if urls.count(u) > 1})]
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
        for r in data.get("related", []):
            if r not in slugs or r == slug:
                errors.append(f"{slug} : lien vers une fiche inconnue ({r})")
        for kind in ("measures", "refusals"):
            for i, row in enumerate(data[kind]):
                checked += check_values(f"{slug}.{kind}[{i}]", row, errors)
        for g in data.get("gallery", []):
            if not (d / g["image"]).is_file():
                errors.append(f"{slug} : image absente {g['image']}")

    sheets = [json.loads((CONTENT / "tests" / s / "data.json").read_text(encoding="utf-8")) for s in slugs]
    check_readme(sheets, "--write" in sys.argv, errors)

    skip = {"node_modules", ".astro", ".git", "__pycache__", "results", "models", "bin"}
    scan_private((p for p in ROOT.rglob("*") if p.is_file() and not skip & set(p.relative_to(ROOT).parts)
                  and p.name != "playbook_config.json"), errors)

    for e in errors:
        print(f"ERREUR  {e}")
    print(f"{len(slugs)} fiches, {checked} chiffres comparés aux données brutes, {len(errors)} erreur(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
