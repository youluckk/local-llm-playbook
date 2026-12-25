"""Live Bleeding-Edge Radar: Hugging Face GGUF/LoRA/drafter drops, r/LocalLLaMA, GitHub engines, and curated X/Twitter sources."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from typing import Any

from core.hardware import compute_safe_launch_plan

USER_AGENT = "local-llm-playbook/1.0"

CURATED_HF_ORGS: list[dict[str, str]] = [
    {"id": "AtomicChat", "tag_en": "Micro-LoRAs, Abliterated, GSQ-RCO, Harness Mods", "tag_fr": "Micro-LoRAs, Uncensored, GSQ-RCO, Mods Agents"},
    {"id": "ggml-org", "tag_en": "Day-0 Official GGUFs + MTP/DFlash Drafters", "tag_fr": "GGUFs Officiels Jour-0 + Drafters MTP/DFlash"},
    {"id": "unsloth", "tag_en": "Dynamic V3.1 Ultra-Quants (UD-IQ2/IQ3)", "tag_fr": "Quants Dynamiques V3.1 (UD-IQ2/IQ3)"},
    {"id": "synthetic0x", "tag_en": "Pareto IQ4_NL_L & Heretic Abliterations", "tag_fr": "Quants Pareto IQ4_NL_L & Heretic Abliterated"},
    {"id": "bartowski", "tag_en": "Day-0 Imatrix Quants Across New Drops", "tag_fr": "Quants Imatrix Jour-0 sur chaque sortie"},
    {"id": "nvidia", "tag_en": "Official Hybrid Mamba-2 & Nemotron GGUFs", "tag_fr": "Modèles Officiels Hybrides Mamba-2 / Nemotron"},
    {"id": "Qwen", "tag_en": "Official Qwen Releases", "tag_fr": "Sorties Officielles Qwen"},
    {"id": "mistralai", "tag_en": "Official Mistral / Ministral / Devstral GGUFs", "tag_fr": "Sorties Officielles Mistral / Devstral"},
]

CURATED_X_SOURCES: list[dict[str, str]] = [
    {
        "handle": "@bebuu_ai",
        "name": "Bebu",
        "url": "https://x.com/bebuu_ai",
        "category": "drops_perf",
        "en": "Tracks bleeding-edge open-weights drops and real engine PR speedups (vLLM/llama.cpp prefetch, Qwen4, long-context hacks). Also maintains open-weights-index.vercel.app.",
        "fr": "Repère en temps réel les drops open-weights et les PRs d'accélération moteur (prefetch NVMe ×2, Qwen4, astuces long-contexte). Créateur de open-weights-index.vercel.app.",
    },
    {
        "handle": "@itsawful911",
        "name": "awful",
        "url": "https://x.com/itsawful911",
        "category": "drops_mods",
        "en": "Ultra-fast alerts on fresh open models (e.g. Nemotron Cascade-3 30B-A3B), coding agent benchmarks, and uncensored/abliterated releases.",
        "fr": "Alertes ultra-rapides sur les nouveaux modèles (ex. Nemotron Cascade-3 30B-A3B), benchmarks d'agents code et variantes uncensored/abliterated.",
    },
    {
        "handle": "@UnslothAI",
        "name": "Unsloth AI",
        "url": "https://x.com/UnslothAI",
        "category": "quants",
        "en": "Pioneers Dynamic V3.1 quantization (UD-IQ2/IQ3), direct GGUF LoRA fine-tuning, and consumer-GPU memory optimizations.",
        "fr": "Pionniers des quants Dynamic V3.1 (UD-IQ2/IQ3), fine-tuning LoRA direct sur GGUF et optimisations VRAM grand public.",
    },
    {
        "handle": "@danielhanchen",
        "name": "Daniel Han",
        "url": "https://x.com/danielhanchen",
        "category": "quants",
        "en": "Co-founder of Unsloth; posts day-0 quantization recipes, perplexity comparisons, and hidden bug fixes in new model releases.",
        "fr": "Co-fondateur d'Unsloth ; publie dès le jour 0 les recettes de quantification, comparatifs perplexité et correctifs sur les nouveaux modèles.",
    },
    {
        "handle": "@gggerganov",
        "name": "Georgi Gerganov",
        "url": "https://x.com/gggerganov",
        "category": "engine",
        "en": "Creator of llama.cpp and ggml. First place to see new architecture support, speculative decoding (MTP/DFlash), and CUDA/Metal speedups.",
        "fr": "Créateur de llama.cpp et ggml. Premier endroit pour voir le support jour-0 des nouvelles architectures, le décodage spéculatif et les gains CUDA/Metal.",
    },
    {
        "handle": "@ggmlorg",
        "name": "GGML Org",
        "url": "https://x.com/ggmlorg",
        "category": "engine",
        "en": "Official llama.cpp organization feed for binary releases, drafter drops, and quantization milestones.",
        "fr": "Compte officiel llama.cpp pour les nouvelles builds, drafters et avancées de quantification.",
    },
    {
        "handle": "@MaximeLabonne",
        "name": "Maxime Labonne",
        "url": "https://x.com/MaximeLabonne",
        "category": "mods",
        "en": "Pioneer of abliteration (refusal removal), model merging, and open-weights leaderboards.",
        "fr": "Référence de l'abliteration (suppression des faux refus), des fusions de modèles et des classements open-weights.",
    },
    {
        "handle": "open-weights-index",
        "name": "Open Weights Index",
        "url": "https://open-weights-index.vercel.app",
        "category": "hub",
        "en": "Clean live index tracking recent open-weight model releases, architectures, and benchmarks.",
        "fr": "Index clair suivant les dernières sorties open-weights, architectures et benchmarks.",
    },
    {
        "handle": "r/LocalLLaMA",
        "name": "Reddit r/LocalLLaMA",
        "url": "https://www.reddit.com/r/LocalLLaMA/",
        "category": "hub",
        "en": "Biggest community hub for real user VRAM tests, quantization benchmarks, and day-0 bug reports.",
        "fr": "Plus grande communauté pour les tests VRAM réels, benchmarks de quants et retours terrain jour-0.",
    },
]

_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL = 300.0


def _get_json(url: str, timeout: float = 12.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _infer_special_tags(repo_id: str, tags: list[str]) -> list[str]:
    blob = (repo_id + " " + " ".join(tags)).lower()
    out: list[str] = []
    if any(k in blob for k in ("uncensored", "abliterat", "heretic")):
        out.append("abliterated")
    if "lora" in blob or "adapter" in blob:
        out.append("micro_lora")
    if any(k in blob for k in ("moe", "a3b", "a4b", "a7b", "mixture-of-experts")):
        out.append("moe")
    if any(k in blob for k in ("nemotron", "mamba", "ssm")):
        out.append("hybrid_mamba")
    if any(k in blob for k in ("gsq", "rco", "imatrix", "ud-", "iq3", "iq2")):
        out.append("dynamic_quant")
    if any(k in blob for k in ("dflash", "mtp", "eagle", "dspark")):
        out.append("speculative_mtp")
    if any(k in blob for k in ("unlooped", "hermes", "pi-lora", "harness")):
        out.append("agent-mod")
    return out


def fetch_hf_radar(org: str = "all", search: str = "", limit: int = 18, force: bool = False) -> dict[str, Any]:
    """Fetch recent GGUF / modded drops directly from public Hugging Face API (zero API key)."""
    cache_key = f"hf:{org}:{search.lower()}:{limit}"
    now = time.time()
    if not force and cache_key in _CACHE and (now - _CACHE[cache_key][0]) < _CACHE_TTL:
        return _CACHE[cache_key][1]

    orgs_to_query = (
        [org]
        if org and org != "all"
        else ["AtomicChat", "ggml-org", "unsloth", "synthetic0x", "nvidia", "bartowski"]
    )
    items_by_id: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    per_org = max(4, min(15, limit if len(orgs_to_query) == 1 else 6))
    for author in orgs_to_query:
        q = {"author": author, "sort": "lastModified", "direction": "-1", "limit": str(per_org)}
        if search.strip():
            q["search"] = search.strip()
        else:
            q["search"] = "GGUF"
        url = "https://huggingface.co/api/models?" + urllib.parse.urlencode(q)
        try:
            data = _get_json(url, timeout=10.0)
            for m in data or []:
                if m.get("gated") or m.get("private"):
                    continue
                rid = m.get("id") or m.get("modelId")
                if not rid:
                    continue
                tags = m.get("tags") or []
                items_by_id[rid] = {
                    "repo": rid,
                    "author": rid.split("/")[0],
                    "name": rid.split("/", 1)[-1],
                    "url": f"https://huggingface.co/{rid}",
                    "last_modified": (m.get("lastModified") or "")[:10],
                    "downloads": int(m.get("downloads") or 0),
                    "likes": int(m.get("likes") or 0),
                    "special_tags": _infer_special_tags(rid, tags),
                }
        except Exception as exc:
            errors.append(f"{author}: {exc}")

    items = sorted(items_by_id.values(), key=lambda x: (x["last_modified"], x["downloads"]), reverse=True)[:limit]
    res = {
        "ok": len(items) > 0 or not errors,
        "items": items,
        "errors": errors,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    _CACHE[cache_key] = (now, res)
    return res


def inspect_hf_repo_ggufs(repo: str, hw: dict[str, Any]) -> dict[str, Any]:
    """List downloadable .gguf files inside a Hugging Face repo with official LFS SHA-256 and live PC fit badges."""
    clean_repo = repo.strip().strip("/")
    info = _get_json(f"https://huggingface.co/api/models/{clean_repo}", timeout=12.0)
    if info.get("gated"):
        raise PermissionError(f"Repository '{clean_repo}' is gated on Hugging Face.")
    commit = info.get("sha") or "main"
    tree = _get_json(f"https://huggingface.co/api/models/{clean_repo}/tree/{commit}", timeout=12.0)

    ggufs: list[dict[str, Any]] = []

    def _collect(entries: list[dict[str, Any]]) -> None:
        for e in entries:
            if e.get("type") == "file" and (e.get("path") or "").endswith(".gguf"):
                p = e["path"]
                lfs = e.get("lfs") or {}
                size = int(lfs.get("size") or e.get("size") or 0)
                sha = lfs.get("oid")
                low = p.lower()
                if "lora" in low:
                    kind = "lora"
                elif any(k in low for k in ("mtp-", "dflash", "dspark", "eagle3")):
                    kind = "drafter"
                elif "mmproj" in low:
                    kind = "mmproj"
                elif "imatrix" in low:
                    kind = "imatrix"
                else:
                    kind = "model"
                is_moe = any(k in (clean_repo + p).lower() for k in ("moe", "a3b", "a4b", "a7b"))
                arch = "nemotron_h_moe" if "nemotron" in clean_repo.lower() else ""
                plan = compute_safe_launch_plan(hw, size_bytes=max(1, size), is_moe=is_moe, architecture=arch) if kind == "model" else None
                ggufs.append(
                    {
                        "path": p,
                        "filename": p.split("/")[-1],
                        "size_bytes": size,
                        "size_gib": round(size / (1024**3), 2),
                        "sha256": sha,
                        "kind": kind,
                        "fit": plan["fit"] if plan else kind,
                        "recommended_ctx": plan["recommended_ctx"] if plan else None,
                    }
                )

    _collect(tree or [])
    # Also inspect up to 4 quantization subdirectories (e.g. unsloth's UD-IQ3_XXS/)
    subdirs = [e["path"] for e in (tree or []) if e.get("type") == "directory" and not e["path"].startswith(".")][:5]
    for sd in subdirs:
        try:
            sub_tree = _get_json(f"https://huggingface.co/api/models/{clean_repo}/tree/{commit}/{urllib.parse.quote(sd)}", timeout=8.0)
            _collect(sub_tree or [])
        except Exception:
            continue

    ggufs.sort(key=lambda x: (0 if x["kind"] == "model" else 1, x["size_bytes"]))
    return {
        "repo": clean_repo,
        "commit": commit,
        "downloads": info.get("downloads", 0),
        "likes": info.get("likes", 0),
        "files": ggufs,
    }


def fetch_reddit_localllama(limit: int = 8, force: bool = False) -> dict[str, Any]:
    """Fetch top recent posts from r/LocalLLaMA (public JSON, zero API key, graceful fallback)."""
    cache_key = f"reddit:{limit}"
    now = time.time()
    if not force and cache_key in _CACHE and (now - _CACHE[cache_key][0]) < _CACHE_TTL:
        return _CACHE[cache_key][1]
    try:
        data = _get_json(f"https://www.reddit.com/r/LocalLLaMA/hot.json?limit={limit + 3}", timeout=8.0)
        posts = []
        for ch in ((data.get("data") or {}).get("children") or []):
            d = ch.get("data") or {}
            if d.get("stickied"):
                continue
            posts.append(
                {
                    "title": d.get("title", ""),
                    "url": "https://www.reddit.com" + (d.get("permalink") or ""),
                    "score": int(d.get("score") or 0),
                    "comments": int(d.get("num_comments") or 0),
                    "flair": d.get("link_flair_text") or "",
                }
            )
            if len(posts) >= limit:
                break
        res = {"ok": True, "posts": posts}
    except Exception as exc:
        res = {"ok": False, "posts": [], "error": str(exc)}
    _CACHE[cache_key] = (now, res)
    return res


def get_radar_directory() -> dict[str, Any]:
    return {
        "hf_orgs": CURATED_HF_ORGS,
        "x_sources": CURATED_X_SOURCES,
    }
