"""Résultats enregistrés : lecture, faits marquants et exports Markdown / HTML."""

from __future__ import annotations

import html
import json
import time
from pathlib import Path
from typing import Any


def load_saved_runs(results_dir: Path) -> list[dict[str, Any]]:
    """Benchmarks terminés, du plus récent au plus ancien."""
    if not results_dir.is_dir():
        return []
    runs: list[dict[str, Any]] = []
    for p in sorted(results_dir.glob("run_*.json"), reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("status") == "completed":
            runs.append(data)
    return runs


def _num(value: float, fr: bool, digits: int = 0) -> str:
    s = f"{value:,.{digits}f}"
    return s.replace(",", "\u202f").replace(".", ",") if fr else s


def compute_verdict(runs: list[dict[str, Any]], hw: dict[str, Any]) -> dict[str, Any]:
    """Faits mesurés sur ce PC. Pas de note globale : vitesse, mémoire et exercices ne s'additionnent pas."""
    if not runs:
        return {"has_runs": False, "winners": {}, "summary_en": "No measurement yet.", "summary_fr": "Aucune mesure pour l'instant."}
    latest: dict[str, dict[str, Any]] = {}
    for r in runs:  # le plus récent d'abord
        latest.setdefault(r["model"]["name"], r)

    def best(key: str) -> dict[str, Any] | None:
        rows = [r for r in latest.values() if (r.get("summary") or {}).get(key)]
        if not rows:
            return None
        top = max(rows, key=lambda r: r["summary"][key])
        return {"run_id": top["run_id"], "model_id": top["model"]["id"], "model_name": top["model"]["name"], "value": top["summary"][key]}

    winners = {"fastest": best("avg_gen_tok_s"), "longest": best("max_verified_ctx")}
    fr, en = [], []
    if winners["fastest"]:
        w = winners["fastest"]
        fr.append(f"Le plus rapide ici : {w['model_name']}, {_num(w['value'], True, 1)} jetons par seconde.")
        en.append(f"Fastest here: {w['model_name']}, {_num(w['value'], False, 1)} tokens per second.")
    if winners["longest"]:
        w = winners["longest"]
        fr.append(f"Le plus long texte bien relu : {w['model_name']}, fenêtre de {_num(w['value'], True)} jetons.")
        en.append(f"Longest text read correctly: {w['model_name']}, {_num(w['value'], False)}-token window.")
    return {"has_runs": True, "models_tested": len(latest), "total_runs": len(runs), "winners": winners,
            "summary_fr": " ".join(fr), "summary_en": " ".join(en)}


def _tables(runs: list[dict[str, Any]], hw: dict[str, Any], site: list[dict[str, Any]], fr: bool) -> list[tuple[str, list[str], list[list[str]]]]:
    """Titre, colonnes et lignes de chaque tableau, communs aux deux exports."""
    n = lambda v, d=0: "" if v is None else _num(v, fr, d)  # noqa: E731
    gb, tok = ("Go", "jetons") if fr else ("GB", "tokens")
    main = []
    for r in runs:
        s, m = r.get("summary") or {}, r["model"]
        main.append([
            m["name"], m.get("quant") or "GGUF", r.get("engine") or "llama.cpp", n(s.get("avg_gen_tok_s"), 1), n(s.get("avg_prefill_tok_s")),
            f"{n((s.get('vram_peak_mib') or 0) / 1024, 1)} {gb}", f"{n(s['max_verified_ctx'])} {tok}" if s.get("max_verified_ctx") else "",
            s.get("quality_score") or "", s.get("freedom_refusals") or "", r["timestamp"][:10],
        ])
    out = [(
        "Modèles mesurés" if fr else "Measured models",
        ["Modèle", "Compression", "Moteur", "Écriture (jetons/s)", "Lecture (jetons/s)", "VRAM max", "Plus long texte relu", "Exercices", "Refus", "Date"] if fr
        else ["Model", "Compression", "Engine", "Writing (tokens/s)", "Reading (tokens/s)", "Peak VRAM", "Longest text recalled", "Exercises", "Refusals", "Date"],
        main,
    )]
    for r in runs:
        points = (r.get("long_context") or {}).get("points") or []
        if not points:
            continue
        rows = []
        for pt in points:
            if pt.get("error"):
                state = ("mémoire insuffisante" if fr else "out of memory") if pt.get("oom") else ("erreur" if fr else "error")
            elif pt.get("recalled"):
                state = "retrouvée" if fr else "found"
            elif pt.get("recalled_in_thinking"):
                state = "dans le raisonnement seulement" if fr else "in the reasoning only"
            else:
                state = "non donnée" if fr else "not given"
            rows.append([n(pt["target_ctx"]), n(pt.get("prompt_tokens")), n(pt.get("prompt_tok_s")), n(pt.get("gen_tok_s"), 1), state])
        out.append((
            f"{'Longs textes' if fr else 'Long texts'} : {r['model']['name']}" if fr else f"Long texts: {r['model']['name']}",
            ["Fenêtre", "Jetons lus", "Lecture (jetons/s)", "Écriture (jetons/s)", "Clé cachée"] if fr
            else ["Window", "Tokens read", "Reading (tokens/s)", "Writing (tokens/s)", "Hidden key"],
            rows,
        ))
    if site:
        out.append((
            f"{'Mesures publiées' if fr else 'Published measurements'} ({site[0]['machine']})",
            ["Modèle", "Moteur", "Écriture (jetons/s)", "Plus long texte relu", "Date"] if fr else ["Model", "Engine", "Writing (tokens/s)", "Longest text recalled", "Date"],
            [[b["title"]["fr" if fr else "en"], b["engine"], n(b["gen_tok_s"], 1), n(b["longest_recalled"]), b["date"]] for b in site],
        ))
    return out


def _header(hw: dict[str, Any], fr: bool) -> str:
    ram = _num(hw["ram"]["total_mib"] / 1024, fr)
    vram = hw["gpu"].get("vram_total_mib") or 0
    gb = "Go" if fr else "GB"
    card = f"{hw['gpu']['name']} ({_num(vram / 1024, fr)} {gb})" if vram else hw["gpu"]["name"]
    return f"{card}, {hw['cpu']['model']}, {ram} {gb} RAM. {time.strftime('%Y-%m-%d', time.gmtime())}."


def export_markdown(runs: list[dict[str, Any]], hw: dict[str, Any], site: list[dict[str, Any]], lang: str = "en") -> str:
    fr = lang.lower().startswith("fr")
    cell = lambda v: str(v).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    lines = [f"# {'Mesures sur ce PC' if fr else 'Measurements on this PC'}", "", _header(hw, fr), "", compute_verdict(runs, hw)["summary_fr" if fr else "summary_en"]]
    for title, cols, rows in _tables(runs, hw, site, fr):
        lines += ["", f"## {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def export_html(runs: list[dict[str, Any]], hw: dict[str, Any], site: list[dict[str, Any]], lang: str = "en") -> str:
    """Page autonome, sans ressource extérieure."""
    fr = lang.lower().startswith("fr")
    e = lambda v: html.escape(str(v))  # noqa: E731
    title = "Mesures sur ce PC" if fr else "Measurements on this PC"
    parts = []
    for name, cols, rows in _tables(runs, hw, site, fr):
        head = "".join(f"<th>{e(c)}</th>" for c in cols)
        body = "".join("<tr>" + "".join(f"<td>{e(v)}</td>" for v in row) + "</tr>" for row in rows)
        parts.append(f"<h2>{e(name)}</h2><div><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")
    return f"""<!doctype html>
<html lang="{'fr' if fr else 'en'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title>
<style>
body {{ margin: 0 auto; max-width: 70rem; padding: 2rem 1.25rem; background: #f2f5f8; color: #14233c; font: 1rem/1.55 system-ui, sans-serif; }}
h1, h2 {{ line-height: 1.2; }} h2 {{ margin-top: 2.5rem; }} div {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }} th, td {{ text-align: left; padding: .6rem 1rem .6rem 0; border-bottom: 1px solid #cdd6e1; vertical-align: top; }} th {{ font-weight: 500; color: #50607a; }}
</style></head><body>
<h1>{e(title)}</h1><p>{e(_header(hw, fr))}</p><p>{e(compute_verdict(runs, hw)['summary_fr' if fr else 'summary_en'])}</p>
{''.join(parts)}
</body></html>
"""
