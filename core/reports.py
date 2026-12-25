"""Auto-verdict engine, reference baseline comparison, and Markdown / JSON / standalone HTML report exporters."""

from __future__ import annotations

import html
import json
import time
from pathlib import Path
from typing import Any


def load_saved_runs(results_dir: Path) -> list[dict[str, Any]]:
    """Load all saved benchmark runs newest-first."""
    if not results_dir.is_dir():
        return []
    runs: list[dict[str, Any]] = []
    for p in sorted(results_dir.glob("run_*.json"), reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("status") == "completed":
                runs.append(data)
        except Exception:
            continue
    return runs


def load_reference_baselines(data_dir: Path) -> list[dict[str, Any]]:
    p = data_dir / "reference_baselines.json"
    if not p.is_file():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []


def compute_verdict(runs: list[dict[str, Any]], hw: dict[str, Any]) -> dict[str, Any]:
    """Compute actionable recommendations & best-in-class winners for the user's computer."""
    if not runs:
        return {
            "has_runs": False,
            "summary_en": "Run at least one benchmark to generate personalized hardware recommendations.",
            "summary_fr": "Lancez au moins un benchmark pour générer des recommandations personnalisées pour votre PC.",
            "winners": {},
            "tips_en": [],
            "tips_fr": [],
        }

    # Keep the latest run per model_id for fair comparison
    latest_by_model: dict[str, dict[str, Any]] = {}
    for r in runs:
        mid = r["model"]["id"]
        if mid not in latest_by_model:
            latest_by_model[mid] = r
    candidates = list(latest_by_model.values())

    def _speed(r: dict[str, Any]) -> float:
        return float((r.get("summary") or {}).get("avg_gen_tok_s") or 0.0)

    def _qual(r: dict[str, Any]) -> float:
        v = (r.get("summary") or {}).get("quality_pass_rate_pct")
        return float(v) if v is not None else -1.0

    def _ctx(r: dict[str, Any]) -> int:
        return int((r.get("summary") or {}).get("max_verified_ctx") or 0)

    fastest = max(candidates, key=_speed)
    with_qual = [r for r in candidates if _qual(r) >= 0]
    best_quality = max(with_qual, key=lambda r: (_qual(r), _speed(r))) if with_qual else None
    with_ctx = [r for r in candidates if _ctx(r) > 0]
    best_ctx = max(with_ctx, key=lambda r: (_ctx(r), _speed(r))) if with_ctx else None

    max_speed = max(1.0, max(_speed(r) for r in candidates))
    max_ctx_val = max(4096, max((_ctx(r) for r in candidates), default=4096))

    def _composite(r: dict[str, Any]) -> float:
        s_norm = _speed(r) / max_speed
        q_norm = (_qual(r) / 100.0) if _qual(r) >= 0 else 0.7
        c_norm = (_ctx(r) / max_ctx_val) if _ctx(r) > 0 else 0.5
        return 0.42 * q_norm + 0.35 * s_norm + 0.23 * c_norm

    overall = max(candidates, key=_composite)

    def _brief(r: dict[str, Any] | None) -> dict[str, Any] | None:
        if not r:
            return None
        sm = r.get("summary") or {}
        return {
            "model_id": r["model"]["id"],
            "model_name": r["model"]["name"],
            "avg_gen_tok_s": sm.get("avg_gen_tok_s"),
            "quality_score": sm.get("quality_score"),
            "quality_pass_rate_pct": sm.get("quality_pass_rate_pct"),
            "max_verified_ctx": sm.get("max_verified_ctx"),
            "vram_peak_mib": sm.get("vram_peak_mib"),
        }

    # Machine-tailored practical tips
    tips_en: list[str] = []
    tips_fr: list[str] = []
    ov_speed = _speed(overall)
    if ov_speed >= 60:
        tips_en.append(f"Excellent interactive speed ({ov_speed} tok/s) — ideal for real-time coding agents and multi-turn chat.")
        tips_fr.append(f"Excellente fluidité interactive ({ov_speed} tok/s) — idéal pour les agents de code et le chat multi-tours.")
    elif ov_speed >= 20:
        tips_en.append(f"Comfortable reading speed ({ov_speed} tok/s) — well suited for daily assistance and long-context review.")
        tips_fr.append(f"Vitesse de lecture confortable ({ov_speed} tok/s) — très adapté à un usage quotidien et à la revue de code.")
    else:
        tips_en.append(f"Throughput is modest ({ov_speed} tok/s). Try a smaller tier model (1.7B–4B) or MoE architecture for snappier replies.")
        tips_fr.append(f"Débit modéré ({ov_speed} tok/s). Essayez un modèle du palier inférieur (1.7B–4B) ou MoE pour plus de réactivité.")

    vram_tot = hw["gpu"].get("vram_total_mib") or 0
    ov_vram = int((overall.get("summary") or {}).get("vram_peak_mib") or 0)
    if vram_tot > 0 and ov_vram > 0:
        ratio = ov_vram / vram_tot
        if ratio > 0.92:
            tips_en.append(f"Peak VRAM reached {ov_vram}/{vram_tot} MiB ({ratio*100:.0f}%). Keep Q4_0/Q8_0 KV cache enabled to prevent OOM.")
            tips_fr.append(f"Pic VRAM atteint : {ov_vram}/{vram_tot} MiB ({ratio*100:.0f} %). Gardez le cache KV Q4_0/Q8_0 actif pour éviter tout OOM.")
        else:
            free_gib = (vram_tot - ov_vram) / 1024.0
            tips_en.append(f"Healthy memory headroom (~{free_gib:.1f} GiB free at peak). You can safely test larger contexts or higher quants.")
            tips_fr.append(f"Marge mémoire confortable (~{free_gib:.1f} Go libres au pic). Vous pouvez tester un contexte plus grand ou un quant supérieur.")

    if best_ctx and _ctx(best_ctx) >= 32768:
        tips_en.append(f"Verified long-context recall up to {_ctx(best_ctx)//1024}K tokens on {best_ctx['model']['name']} without OOM.")
        tips_fr.append(f"Rappel long-contexte vérifié jusqu'à {_ctx(best_ctx)//1024}K tokens sur {best_ctx['model']['name']} sans OOM.")

    summary_en = (
        f"Best overall model on your {hw['gpu']['name']}: {overall['model']['name']} "
        f"({ov_speed} tok/s"
        + (f", quality {overall['summary'].get('quality_score')}" if overall["summary"].get("quality_score") else "")
        + (f", verified {_ctx(overall)//1024}K ctx" if _ctx(overall) else "")
        + ")."
    )
    summary_fr = (
        f"Meilleur modèle global sur votre {hw['gpu']['name']} : {overall['model']['name']} "
        f"({ov_speed} tok/s"
        + (f", qualité {overall['summary'].get('quality_score')}" if overall["summary"].get("quality_score") else "")
        + (f", contexte vérifié {_ctx(overall)//1024}K" if _ctx(overall) else "")
        + ")."
    )

    return {
        "has_runs": True,
        "models_tested": len(candidates),
        "total_runs": len(runs),
        "summary_en": summary_en,
        "summary_fr": summary_fr,
        "winners": {
            "overall": _brief(overall),
            "fastest": _brief(fastest),
            "best_quality": _brief(best_quality),
            "best_context": _brief(best_ctx),
        },
        "tips_en": tips_en,
        "tips_fr": tips_fr,
    }


def export_markdown(runs: list[dict[str, Any]], hw: dict[str, Any], baselines: list[dict[str, Any]], lang: str = "en") -> str:
    """Generate a clean, shareable GitHub-flavored Markdown benchmark report."""
    verdict = compute_verdict(runs, hw)
    fr = lang.lower().startswith("fr")
    now = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())

    lines: list[str] = []
    if fr:
        lines.append("# Rapport de Benchmark — Local LLM Playbook")
        lines.append(f"\n*Généré le {now}*\n")
        lines.append("## 1. Configuration matérielle détectée\n")
        lines.append(f"- **OS / Arch** : `{hw['os']}` / `{hw['arch']}`")
        lines.append(f"- **CPU** : {hw['cpu']['model']} ({hw['cpu']['physical_cores']} cœurs physiques)")
        lines.append(f"- **RAM** : {hw['ram']['total_mib'] / 1024:.1f} Go")
        lines.append(f"- **GPU / Backend** : {hw['gpu']['name']} (`{hw['gpu']['backend']}`, {hw['gpu']['vram_total_mib'] / 1024:.1f} Go)")
        lines.append(f"- **Palier détecté** : {hw['tier']['label_fr']}\n")
        lines.append("## 2. Verdict & Recommandation\n")
        lines.append(f"> **{verdict['summary_fr']}**\n")
        for tip in verdict["tips_fr"]:
            lines.append(f"- {tip}")
        lines.append("\n## 3. Tableau comparatif des modèles testés\n")
        lines.append("| Modèle | Taille | Chargement | Prefill (tok/s) | Génération (tok/s) | Pic VRAM | Temp / Conso | Qualité | Contexte vérifié |")
    else:
        lines.append("# Local LLM Playbook — Benchmark Report")
        lines.append(f"\n*Generated on {now}*\n")
        lines.append("## 1. Detected Hardware\n")
        lines.append(f"- **OS / Arch**: `{hw['os']}` / `{hw['arch']}`")
        lines.append(f"- **CPU**: {hw['cpu']['model']} ({hw['cpu']['physical_cores']} physical cores)")
        lines.append(f"- **RAM**: {hw['ram']['total_mib'] / 1024:.1f} GiB")
        lines.append(f"- **GPU / Backend**: {hw['gpu']['name']} (`{hw['gpu']['backend']}`, {hw['gpu']['vram_total_mib'] / 1024:.1f} GiB)")
        lines.append(f"- **Tier**: {hw['tier']['label_en']}\n")
        lines.append("## 2. Auto-Verdict & Recommendations\n")
        lines.append(f"> **{verdict['summary_en']}**\n")
        for tip in verdict["tips_en"]:
            lines.append(f"- {tip}")
        lines.append("\n## 3. Tested Models Comparison\n")
        lines.append("| Model | Size | Load | Prefill (tok/s) | Decode (tok/s) | Peak VRAM | Temp / Power | Quality | Max Verified Ctx |")

    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in runs:
        m = r["model"]
        s = r.get("summary") or {}
        vram_str = f"{s.get('vram_peak_mib', 0)} MiB" if s.get("vram_peak_mib") else "CPU"
        tp_str = (
            f"{s['temp_peak_c']}°C · {s['power_peak_w']}W"
            if s.get("temp_peak_c") is not None and s.get("power_peak_w") is not None
            else "—"
        )
        q_str = s.get("quality_score") or "—"
        if s.get("freedom_refusals") is not None:
            q_str = f"{q_str} · ref:{s['freedom_refusals']}"
        c_str = f"{s['max_verified_ctx']//1024}K" if s.get("max_verified_ctx") else "—"
        lines.append(
            f"| **{m['name']}** (`{m.get('quant') or 'GGUF'}`) | {m['size_gib']} GiB | {s.get('load_s', 0)}s | "
            f"{s.get('avg_prefill_tok_s', 0)} | **{s.get('avg_gen_tok_s', 0)}** | {vram_str} | {tp_str} | {q_str} | {c_str} |"
        )

    # Long-context details if any
    sec_num = 4
    lc_runs = [r for r in runs if (r.get("long_context") or {}).get("points")]
    if lc_runs:
        lines.append(f"\n## {sec_num}. Long-Context & Needle-in-a-Haystack\n" if not fr else f"\n## {sec_num}. Long-Contexte & Needle-in-a-Haystack\n")
        sec_num += 1
        for r in lc_runs[:6]:
            lines.append(f"### {r['model']['name']}\n")
            lines.append("| Target Ctx | Prompt Tokens | Prefill (tok/s) | Decode (tok/s) | VRAM (MiB) | Needle |")
            lines.append("|---:|---:|---:|---:|---:|:---:|")
            for pt in r["long_context"]["points"]:
                if pt.get("error"):
                    lines.append(f"| {pt['target_ctx']//1024}K | — | — | — | — | {'OOM' if pt.get('oom') else 'ERR'} |")
                else:
                    tag = "PASS" if (pt.get("recalled") or pt.get("recalled_in_thinking")) else "FAIL"
                    lines.append(
                        f"| {pt['target_ctx']//1024}K | {pt.get('prompt_tokens', '—')} | "
                        f"{pt.get('prompt_tok_s', '—')} | {pt.get('gen_tok_s', '—')} | "
                        f"{pt.get('vram_used_mib', '—')} | **{tag}** |"
                    )
            lines.append("")

    if baselines:
        lines.append(f"\n## {sec_num}. Reference Machine Baselines\n" if not fr else f"\n## {sec_num}. Machines de référence\n")
        lines.append("| Reference Machine | Model Class | Gen Speed (tok/s) | Verified Ctx | Type |")
        lines.append("|---|---|---:|---:|---|")
        for b in baselines:
            lines.append(
                f"| {b['machine']} | {b['model_example']} | {b['gen_tok_s']} | {b['verified_ctx']} | {b['source_type']} |"
            )

    return "\n".join(lines) + "\n"


def export_html(runs: list[dict[str, Any]], hw: dict[str, Any], baselines: list[dict[str, Any]], lang: str = "en") -> str:
    """Export a completely self-contained, zero-CDN HTML report with inline SVG charts."""
    verdict = compute_verdict(runs, hw)
    fr = lang.lower().startswith("fr")
    title = "Rapport Local LLM Playbook" if fr else "Local LLM Playbook Report"
    verdict_txt = verdict["summary_fr"] if fr else verdict["summary_en"]
    tips = verdict["tips_fr"] if fr else verdict["tips_en"]

    # Build inline SVG horizontal bar chart of generation speed
    max_tok = max([float((r.get("summary") or {}).get("avg_gen_tok_s") or 0.0) for r in runs] + [1.0])
    bar_rows = []
    svg_h = max(80, len(runs) * 42 + 24)
    for idx, r in enumerate(runs[:12]):
        y = 14 + idx * 42
        val = float((r.get("summary") or {}).get("avg_gen_tok_s") or 0.0)
        w = max(4, int((val / max_tok) * 420))
        lbl = html.escape(r["model"]["name"][:28])
        bar_rows.append(
            f'<text x="0" y="{y + 18}" fill="#d6d3cd" font-size="12" font-family="monospace">{lbl}</text>'
            f'<rect x="210" y="{y + 4}" width="{w}" height="20" rx="4" fill="#d97745" />'
            f'<text x="{218 + w}" y="{y + 18}" fill="#f5f3ee" font-size="12" font-family="monospace">{val:.1f} tok/s</text>'
        )
    svg_chart = (
        f'<svg viewBox="0 0 720 {svg_h}" width="100%" xmlns="http://www.w3.org/2000/svg">'
        + "".join(bar_rows)
        + "</svg>"
    )

    rows_html = []
    for r in runs:
        m = r["model"]
        s = r.get("summary") or {}
        rows_html.append(
            "<tr>"
            f"<td><strong>{html.escape(m['name'])}</strong><br><small>{html.escape(m.get('publisher', ''))} · {m['size_gib']} GiB</small></td>"
            f"<td>{s.get('load_s', 0)}s</td>"
            f"<td>{s.get('avg_prefill_tok_s', 0)}</td>"
            f"<td><strong>{s.get('avg_gen_tok_s', 0)} tok/s</strong></td>"
            f"<td>{s.get('vram_peak_mib', 0)} MiB</td>"
            f"<td>{html.escape(str(s.get('quality_score') or '—'))}</td>"
            f"<td>{(str(s['max_verified_ctx']//1024) + 'K') if s.get('max_verified_ctx') else '—'}</td>"
            "</tr>"
        )

    tips_html = "".join(f"<li>{html.escape(t)}</li>" for t in tips)
    base_html = "".join(
        f"<tr><td>{html.escape(b['machine'])}</td><td>{html.escape(b['model_example'])}</td>"
        f"<td>{b['gen_tok_s']} tok/s</td><td>{html.escape(b['verified_ctx'])}</td><td>{html.escape(b['source_type'])}</td></tr>"
        for b in baselines
    )

    return f"""<!DOCTYPE html>
<html lang="{'fr' if fr else 'en'}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)}</title>
<style>
  body {{ margin:0; padding:32px; background:#121316; color:#eae6df; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height:1.5; }}
  .wrap {{ max-width:980px; margin:0 auto; }}
  h1, h2 {{ font-weight:600; letter-spacing:-0.02em; }}
  .meta {{ color:#9b968e; font-size:14px; margin-bottom:24px; }}
  .card {{ background:#1a1c21; border:1px solid #2b2e36; border-radius:10px; padding:20px 24px; margin-bottom:20px; }}
  .verdict {{ border-left:4px solid #d97745; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid #2b2e36; }}
  th {{ color:#9b968e; font-size:12px; text-transform:uppercase; letter-spacing:0.06em; }}
  small {{ color:#9b968e; }}
  ul {{ margin:10px 0 0 18px; color:#d6d3cd; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{html.escape(title)}</h1>
  <div class="meta">
    {html.escape(hw['gpu']['name'])} ({html.escape(hw['gpu']['backend'].upper())}) ·
    {html.escape(hw['cpu']['model'])} · {hw['ram']['total_mib']/1024:.1f} GiB RAM ·
    {time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
  </div>
  <div class="card verdict">
    <h2>{'Verdict & Recommandations' if fr else 'Auto-Verdict & Recommendations'}</h2>
    <p><strong>{html.escape(verdict_txt)}</strong></p>
    <ul>{tips_html}</ul>
  </div>
  <div class="card">
    <h2>{'Débit de génération (tok/s)' if fr else 'Generation Speed (tok/s)'}</h2>
    {svg_chart}
  </div>
  <div class="card">
    <h2>{'Résultats détaillés' if fr else 'Detailed Results'}</h2>
    <table>
      <thead><tr><th>Model</th><th>Load</th><th>Prefill</th><th>Decode</th><th>Peak VRAM</th><th>Quality</th><th>Max Ctx</th></tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </div>
  <div class="card">
    <h2>{'Machines de référence' if fr else 'Reference Machine Baselines'}</h2>
    <table>
      <thead><tr><th>Machine</th><th>Model</th><th>Speed</th><th>Context</th><th>Source</th></tr></thead>
      <tbody>{base_html}</tbody>
    </table>
  </div>
</div>
</body>
</html>
"""
