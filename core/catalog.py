"""Curated 100%-verified official GGUF model catalog + local disk discovery & audit caching."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import verify_gguf
from core.hardware import compute_safe_launch_plan

# Every entry below comes strictly from an official model publisher (Qwen, Mistral AI, NVIDIA,
# or ggml-org official llama.cpp builds for Google Gemma / Qwen / NVIDIA), pinned to an exact
# Hugging Face commit SHA, with exact LFS SHA-256 and stream-verified clean GGUF Jinja2 templates.
VERIFIED_CATALOG: list[dict[str, Any]] = [
    # ------------------------------------------------------------------
    # TIER 1: Entry / CPU / 4-8 GB VRAM / 8 GB Apple Silicon
    # ------------------------------------------------------------------
    {
        "id": "qwen3-1.7b",
        "name": "Qwen3 1.7B",
        "publisher": "Qwen",
        "repo": "Qwen/Qwen3-1.7B-GGUF",
        "commit": "90862c4b9d2787eaed51d12237eafdfe7c5f6077",
        "file": "Qwen3-1.7B-Q8_0.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf",
        "size_bytes": 1834426016,
        "sha256": "061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a",
        "quant": "Q8_0",
        "params": "1.7B",
        "architecture": "qwen3",
        "is_moe": False,
        "native_ctx": 40960,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "tags": ["ultra-fast", "cpu-friendly", "smoke-test"],
        "verified_date": "2026-12-25",
        "description_en": "Ultra-fast 1.7B model at near-lossless Q8_0. Ideal for instant smoke tests, laptops, and CPU-only machines.",
        "description_fr": "Modèle ultra-rapide 1.7B en Q8_0 quasi sans perte. Idéal pour un premier test éclair, les portables et les PC sans GPU.",
    },
    {
        "id": "ministral-3-3b",
        "name": "Ministral 3 3B Instruct",
        "publisher": "Mistral AI",
        "repo": "mistralai/Ministral-3-3B-Instruct-2512-GGUF",
        "commit": "eb599d408350ea2bb60452cb86be7c7b2fc28227",
        "file": "Ministral-3-3B-Instruct-2512-Q4_K_M.gguf",
        "url": "https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-GGUF/resolve/eb599d408350ea2bb60452cb86be7c7b2fc28227/Ministral-3-3B-Instruct-2512-Q4_K_M.gguf",
        "size_bytes": 2147023008,
        "sha256": "9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8",
        "quant": "Q4_K_M",
        "params": "3B",
        "architecture": "mistral3",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "tags": ["fast", "multilingual", "long-context"],
        "verified_date": "2026-12-25",
        "description_en": "Official Mistral AI compact 3B model with 256K native context and strong French/English fluency.",
        "description_fr": "Modèle compact 3B officiel de Mistral AI avec 256K de contexte natif et excellent niveau FR/EN.",
    },
    {
        "id": "gemma-3-4b",
        "name": "Gemma 3 4B IT",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-3-4b-it-GGUF",
        "commit": "d0976223747697cb51e056d85c532013931fe52e",
        "file": "gemma-3-4b-it-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-3-4b-it-GGUF/resolve/d0976223747697cb51e056d85c532013931fe52e/gemma-3-4b-it-Q4_K_M.gguf",
        "size_bytes": 2489757856,
        "sha256": "882e8d2db44dc554fb0ea5077cb7e4bc49e7342a1f0da57901c0802ea21a0863",
        "quant": "Q4_K_M",
        "params": "4B",
        "architecture": "gemma3",
        "is_moe": False,
        "native_ctx": 131072,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "tags": ["general", "fast", "128k-ctx"],
        "verified_date": "2026-12-25",
        "description_en": "Google Gemma 3 4B built by ggml-org. Crisp general chat and 128K context in just 2.3 GiB.",
        "description_fr": "Google Gemma 3 4B compilé par ggml-org. Excellent modèle généraliste à contexte 128K dans 2,3 Go.",
    },
    {
        "id": "qwen3-4b",
        "name": "Qwen3 4B",
        "publisher": "Qwen",
        "repo": "Qwen/Qwen3-4B-GGUF",
        "commit": "bc640142c66e1fdd12af0bd68f40445458f3869b",
        "file": "Qwen3-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf",
        "size_bytes": 2497280256,
        "sha256": "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
        "quant": "Q4_K_M",
        "params": "4B",
        "architecture": "qwen3",
        "is_moe": False,
        "native_ctx": 40960,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "tags": ["reasoning", "code", "balanced"],
        "verified_date": "2026-12-25",
        "description_en": "High punch-per-gigabyte 4B model with built-in thinking mode and strong coding/logic accuracy.",
        "description_fr": "Excellent rapport intelligence/taille en 4B avec mode réflexion intégré et très bon niveau en code et logique.",
    },
    {
        "id": "nemotron-3-nano-4b",
        "name": "NVIDIA Nemotron 3 Nano 4B",
        "publisher": "NVIDIA",
        "repo": "nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF",
        "commit": "ba223d14e45525f7fae81db77ea8cabeb2fc6c25",
        "file": "NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF/resolve/ba223d14e45525f7fae81db77ea8cabeb2fc6c25/NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "size_bytes": 2837072864,
        "sha256": "be5d9a656a51922f24f1f09a759cebb694e1f5d9728bf0ef9f8c972c5a0b5ef2",
        "quant": "Q4_K_M",
        "params": "4B",
        "architecture": "nemotron_h",
        "is_moe": False,
        "native_ctx": 1048576,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g", "mid_12g"],
        "tags": ["hybrid-mamba", "long-context", "ultra-low-kv"],
        "verified_date": "2026-12-25",
        "description_en": "Official NVIDIA hybrid Mamba-2/Attention 4B model with tiny KV cache and 1M native context window.",
        "description_fr": "Modèle officiel NVIDIA hybride Mamba-2/Attention 4B à cache KV minuscule et contexte natif 1M.",
    },
    # ------------------------------------------------------------------
    # TIER 2: Mid-Range / 8-16 GB VRAM / 16-24 GB Apple Silicon
    # ------------------------------------------------------------------
    {
        "id": "qwen3-8b",
        "name": "Qwen3 8B",
        "publisher": "Qwen",
        "repo": "Qwen/Qwen3-8B-GGUF",
        "commit": "7c41481f57cb95916b40956ab2f0b139b296d974",
        "file": "Qwen3-8B-Q4_K_M.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/7c41481f57cb95916b40956ab2f0b139b296d974/Qwen3-8B-Q4_K_M.gguf",
        "size_bytes": 5027783488,
        "sha256": "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785",
        "quant": "Q4_K_M",
        "params": "8B",
        "architecture": "qwen3",
        "is_moe": False,
        "native_ctx": 40960,
        "min_tier": "entry_8g",
        "recommended_tiers": ["entry_8g", "mid_12g"],
        "tags": ["all-rounder", "code", "reasoning"],
        "verified_date": "2026-12-25",
        "description_en": "Golden 8 GB VRAM / 16 GB Mac all-rounder. Fast generation, strong code synthesis, and reliable reasoning.",
        "description_fr": "Référence polyvalente pour GPU 8 Go / Mac 16 Go. Rapide, solide en code et fiable en raisonnement.",
    },
    {
        "id": "ministral-3-8b",
        "name": "Ministral 3 8B Instruct",
        "publisher": "Mistral AI",
        "repo": "mistralai/Ministral-3-8B-Instruct-2512-GGUF",
        "commit": "0102285ad796bd99af90f58de616092e5630e970",
        "file": "Ministral-3-8B-Instruct-2512-Q4_K_M.gguf",
        "url": "https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF/resolve/0102285ad796bd99af90f58de616092e5630e970/Ministral-3-8B-Instruct-2512-Q4_K_M.gguf",
        "size_bytes": 5198911904,
        "sha256": "33e7a72cf5e6e2cfc2f2847075acc013d68bba023e35310cef86b5cf8fdca761",
        "quant": "Q4_K_M",
        "params": "8B",
        "architecture": "mistral3",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "entry_8g",
        "recommended_tiers": ["entry_8g", "mid_12g"],
        "tags": ["multilingual", "long-context", "direct"],
        "verified_date": "2026-12-25",
        "description_en": "Official Mistral AI 8B model with 256K native context, crisp instruction following, and top-tier French.",
        "description_fr": "Modèle 8B officiel de Mistral AI avec 256K de contexte natif, suivi d'instructions précis et excellent français.",
    },
    {
        "id": "gemma-3-12b",
        "name": "Gemma 3 12B IT",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-3-12b-it-GGUF",
        "commit": "ec0cbabd8dbff316f659876a50202295c3c4a314",
        "file": "gemma-3-12b-it-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-3-12b-it-GGUF/resolve/ec0cbabd8dbff316f659876a50202295c3c4a314/gemma-3-12b-it-Q4_K_M.gguf",
        "size_bytes": 7300574976,
        "sha256": "7bb69bff3f48a7b642355d64a90e481182a7794707b3133890646b1efa778ff5",
        "quant": "Q4_K_M",
        "params": "12B",
        "architecture": "gemma3",
        "is_moe": False,
        "native_ctx": 131072,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "tags": ["general", "writing", "128k-ctx"],
        "verified_date": "2026-12-25",
        "description_en": "Sweet spot for 10–12 GB GPUs and 16 GB Macs. High writing quality with sliding-window memory efficiency.",
        "description_fr": "Équilibre parfait pour GPU 10–12 Go et Mac 16 Go. Très belle qualité rédactionnelle et contexte efficace.",
    },
    {
        "id": "ministral-3-14b",
        "name": "Ministral 3 14B Instruct",
        "publisher": "Mistral AI",
        "repo": "mistralai/Ministral-3-14B-Instruct-2512-GGUF",
        "commit": "74fac473c43357d7fb2671713608183cc72496d0",
        "file": "Ministral-3-14B-Instruct-2512-Q4_K_M.gguf",
        "url": "https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512-GGUF/resolve/74fac473c43357d7fb2671713608183cc72496d0/Ministral-3-14B-Instruct-2512-Q4_K_M.gguf",
        "size_bytes": 8239593024,
        "sha256": "824e0f3373e69b84f2cae46fdcb9bd1ebc6ab3bfc7acc125d818b7b8178cc613",
        "quant": "Q4_K_M",
        "params": "14B",
        "architecture": "mistral3",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "tags": ["multilingual", "code", "long-context"],
        "verified_date": "2026-12-25",
        "description_en": "Official Mistral AI 14B dense flagship for 12–16 GB VRAM. Fast, concise, and strong in both English and French.",
        "description_fr": "Modèle dense 14B officiel de Mistral AI pour GPU 12–16 Go. Rapide, concis et excellent en français comme en anglais.",
    },
    {
        "id": "qwen3-14b",
        "name": "Qwen3 14B",
        "publisher": "Qwen",
        "repo": "Qwen/Qwen3-14B-GGUF",
        "commit": "530227a7d994db8eca5ab5ced2fb692b614357fd",
        "file": "Qwen3-14B-Q4_K_M.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-14B-GGUF/resolve/530227a7d994db8eca5ab5ced2fb692b614357fd/Qwen3-14B-Q4_K_M.gguf",
        "size_bytes": 9001752960,
        "sha256": "500a8806e85ee9c83f3ae08420295592451379b4f8cf2d0f41c15dffeb6b81f0",
        "quant": "Q4_K_M",
        "params": "14B",
        "architecture": "qwen3",
        "is_moe": False,
        "native_ctx": 40960,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "tags": ["flagship-12g", "reasoning", "code"],
        "verified_date": "2026-12-25",
        "description_en": "Flagship dense 14B model fitting completely in 12 GB VRAM. Outstanding code, math, and analytical depth.",
        "description_fr": "Modèle dense 14B de référence tenant 100 % dans 12 Go de VRAM. Très fort en code, logique et analyse.",
    },
    # ------------------------------------------------------------------
    # TIER 3: High-End / 16-24 GB+ VRAM / 32 GB+ Apple Silicon
    # (MoE models also run smoothly on 12 GB VRAM via llama.cpp --moe-cache-fit!)
    # ------------------------------------------------------------------
    {
        "id": "gemma-4-26b-a4b",
        "name": "Gemma 4 26B-A4B MoE",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-4-26B-A4B-it-GGUF",
        "commit": "1ca99aae748b4b01f609fa51eb23682ee5f00b85",
        "file": "gemma-4-26B-A4B-it-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/resolve/1ca99aae748b4b01f609fa51eb23682ee5f00b85/gemma-4-26B-A4B-it-Q4_0.gguf",
        "size_bytes": 14618145824,
        "sha256": "d208665ab1cd3a69f7a9a4bc59430e8448c8093d9b06334f566ac59d6d504a03",
        "quant": "Q4_0",
        "params": "26B (4B active)",
        "architecture": "gemma4",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "tags": ["moe", "fast", "256k-ctx"],
        "verified_date": "2026-12-25",
        "description_en": "Sparse Mixture-of-Experts Gemma 4 (4B active params). Fits 16–24 GB VRAM natively or 12 GB via MoE cache.",
        "description_fr": "Gemma 4 Mixture-of-Experts (4B actifs). Tient sur 16–24 Go VRAM nativement ou 12 Go via cache MoE.",
    },
    {
        "id": "gemma-3-27b",
        "name": "Gemma 3 27B IT",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-3-27b-it-GGUF",
        "commit": "f94c25afed0072339c5fa3b705a7b4222afe5f62",
        "file": "gemma-3-27b-it-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-3-27b-it-GGUF/resolve/f94c25afed0072339c5fa3b705a7b4222afe5f62/gemma-3-27b-it-Q4_K_M.gguf",
        "size_bytes": 16546404736,
        "sha256": "edc9aff4d811a285b9157618130b08688b0768d94ee5355b02dc0cb713012e15",
        "quant": "Q4_K_M",
        "params": "27B",
        "architecture": "gemma3",
        "is_moe": False,
        "native_ctx": 131072,
        "min_tier": "high_24g",
        "recommended_tiers": ["high_24g"],
        "tags": ["dense-flagship", "writing", "reasoning"],
        "verified_date": "2026-12-25",
        "description_en": "Dense 27B powerhouse for 24 GB GPUs or 32 GB+ Apple Silicon Macs.",
        "description_fr": "Modèle dense 27B haute qualité pour GPU 24 Go ou Mac Apple Silicon 32 Go+.",
    },
    {
        "id": "qwen3-coder-30b-a3b",
        "name": "Qwen3-Coder 30B-A3B",
        "publisher": "Qwen (ggml-org)",
        "repo": "ggml-org/Qwen3-Coder-30B-A3B-Instruct-GGUF",
        "commit": "ef85c7f175f00be8af4e1de0c14e59ce7e5d0db3",
        "file": "Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/ef85c7f175f00be8af4e1de0c14e59ce7e5d0db3/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf",
        "size_bytes": 17988419552,
        "sha256": "f6050b4da22869aa3fb9d94bb3314e9fc5a027d4741c1f97761c387d6b2b2335",
        "quant": "Q4_K_M",
        "params": "30B (3B active)",
        "architecture": "qwen3moe",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["high_24g", "mid_12g"],
        "tags": ["moe", "code-flagship", "256k-ctx"],
        "verified_date": "2026-12-25",
        "description_en": "Blazing-fast 30B MoE coding specialist (3B active). Full VRAM on 24 GB GPUs, or hybrid MoE cache on 12 GB + 32 GB RAM.",
        "description_fr": "Spécialiste code 30B MoE ultra-rapide (3B actifs). 100 % VRAM sur GPU 24 Go, ou cache MoE hybride sur 12 Go + 32 Go RAM.",
    },
    {
        "id": "nemotron-3.5-30b-a3b",
        "name": "NVIDIA Nemotron 3.5 Lightning 30B-A3B",
        "publisher": "NVIDIA (ggml-org)",
        "repo": "ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF",
        "commit": "75d8aba6a80eb9481ae3802f39ed8abb06d6e2e0",
        "file": "NVIDIA-Nemotron-3.5-Lightning-30B-A3B-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF/resolve/75d8aba6a80eb9481ae3802f39ed8abb06d6e2e0/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-Q4_0.gguf",
        "size_bytes": 18898091616,
        "sha256": "b09a3de2c7459c63590e23f4ddc52670d12dc7c28fd834e71cb6c917423b133b",
        "quant": "Q4_0",
        "params": "30B (3B active)",
        "architecture": "nemotron_h_moe",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["high_24g", "mid_12g"],
        "tags": ["moe", "hybrid-mamba", "ultra-low-kv", "long-context"],
        "verified_date": "2026-12-25",
        "description_en": "NVIDIA hybrid Mamba-2 + MoE 30B-A3B with tiny KV cache and huge throughput on 24 GB GPUs or 12 GB + 32 GB RAM.",
        "description_fr": "Hybride Mamba-2 + MoE 30B-A3B de NVIDIA avec cache KV minuscule et débit très élevé sur 24 Go VRAM ou 12 Go + 32 Go RAM.",
    },
]

CATALOG_BY_ID: dict[str, dict[str, Any]] = {m["id"]: m for m in VERIFIED_CATALOG}
CATALOG_BY_FILE: dict[str, dict[str, Any]] = {m["file"]: m for m in VERIFIED_CATALOG}


def _load_audit_cache(models_dir: Path) -> dict[str, Any]:
    p = models_dir / ".audit_cache.json"
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_audit_cache_entry(models_dir: Path, filename: str, file_path: Path, report: dict[str, Any]) -> None:
    models_dir.mkdir(parents=True, exist_ok=True)
    cache = _load_audit_cache(models_dir)
    st = file_path.stat()
    cache[filename] = {
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
        "audited_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": bool(report.get("passed")),
        "sha256": report.get("sha256"),
        "sha256_match": report.get("sha256_match"),
        "architecture": report.get("architecture"),
        "model_name": report.get("model_name"),
        "context_length": report.get("context_length"),
        "expert_count": report.get("expert_count"),
        "trailing_bytes": report.get("trailing_bytes"),
        "issues": report.get("issues", []),
        "warnings": report.get("warnings", []),
    }
    (models_dir / ".audit_cache.json").write_text(json.dumps(cache, indent=2), encoding="utf-8")


def get_cached_audit(models_dir: Path, filename: str, file_path: Path) -> dict[str, Any] | None:
    cache = _load_audit_cache(models_dir)
    entry = cache.get(filename)
    if not entry or not file_path.is_file():
        return None
    st = file_path.stat()
    if entry.get("size") == st.st_size and entry.get("mtime_ns") == st.st_mtime_ns:
        return entry
    return None


def verify_model_file(
    models_dir: Path,
    file_path: Path,
    expected_sha256: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Audit a GGUF file (using cache if unchanged and already verified with same expected hash)."""
    filename = file_path.name
    if not force:
        cached = get_cached_audit(models_dir, filename, file_path)
        if cached and (expected_sha256 is None or (cached.get("sha256") or "").lower() == expected_sha256.lower()):
            return cached
    report = verify_gguf.audit_gguf_dict(str(file_path), expected_sha256=expected_sha256, skip_sha256=False)
    save_audit_cache_entry(models_dir, filename, file_path, report)
    return get_cached_audit(models_dir, filename, file_path) or report


def list_models_for_hardware(models_dir: Path, hw: dict[str, Any]) -> dict[str, Any]:
    """Return verified catalog entries + any extra local .gguf files with live fit plans & audit status."""
    models_dir.mkdir(parents=True, exist_ok=True)
    tier_id = hw["tier"]["id"]
    catalog_items = []

    for entry in VERIFIED_CATALOG:
        fpath = models_dir / entry["file"]
        installed = fpath.is_file()
        audit = get_cached_audit(models_dir, entry["file"], fpath) if installed else None
        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
        )
        catalog_items.append(
            {
                **entry,
                "source": "catalog",
                "size_gib": round(entry["size_bytes"] / (1024**3), 2),
                "installed": installed,
                "local_path": str(fpath) if installed else None,
                "audit": audit,
                "recommended_for_pc": tier_id in entry["recommended_tiers"],
                "plan": plan,
            }
        )

    # Discreet Advanced section: discover any extra user-supplied .gguf files in models/
    local_custom: list[dict[str, Any]] = []
    for fpath in sorted(models_dir.glob("*.gguf")):
        if fpath.name in CATALOG_BY_FILE:
            continue
        if "mmproj" in fpath.name.lower() or "lora" in fpath.name.lower():
            continue
        size = fpath.stat().st_size
        audit = get_cached_audit(models_dir, fpath.name, fpath)
        arch = (audit or {}).get("architecture") or ""
        native_ctx = (audit or {}).get("context_length") or 32768
        is_moe = bool((audit or {}).get("expert_count")) or ("moe" in arch.lower()) or ("a3b" in fpath.name.lower())
        plan = compute_safe_launch_plan(hw, size_bytes=size, native_ctx=native_ctx, is_moe=is_moe, architecture=arch)
        local_custom.append(
            {
                "id": f"local:{fpath.name}",
                "name": (audit or {}).get("model_name") or fpath.stem,
                "publisher": "Local File",
                "file": fpath.name,
                "size_bytes": size,
                "size_gib": round(size / (1024**3), 2),
                "architecture": arch or "unverified",
                "is_moe": is_moe,
                "native_ctx": native_ctx,
                "source": "local",
                "installed": True,
                "local_path": str(fpath),
                "audit": audit,
                "plan": plan,
            }
        )

    return {
        "tier": hw["tier"],
        "catalog": catalog_items,
        "local_custom": local_custom,
    }


def resolve_model_record(model_id: str, models_dir: Path, hw: dict[str, Any]) -> dict[str, Any]:
    """Resolve either a verified catalog model ID or a `local:<filename>` model and enforce security audit."""
    if model_id in CATALOG_BY_ID:
        entry = CATALOG_BY_ID[model_id]
        fpath = models_dir / entry["file"]
        if not fpath.is_file():
            raise FileNotFoundError(f"Model '{model_id}' is not downloaded yet ({fpath}).")
        audit = verify_model_file(models_dir, fpath, expected_sha256=entry["sha256"])
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(
                f"Blocked model '{model_id}': verify_gguf security audit failed ({issues})."
            )
        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
        )
        return {
            **entry,
            "source": "catalog",
            "local_path": str(fpath),
            "audit": audit,
            "plan": plan,
        }

    if model_id.startswith("local:"):
        raw_name = model_id.split("local:", 1)[1]
        fname = os.path.basename(raw_name)
        if not fname or fname != raw_name or fname in (".", ".."):
            raise FileNotFoundError(f"Invalid local GGUF filename: {raw_name}")
        fpath = models_dir / fname
        if fpath.parent.resolve() != models_dir.resolve() or not fpath.is_file():
            raise FileNotFoundError(f"Local GGUF file not found in models/: {fname}")
        audit = verify_model_file(models_dir, fpath, expected_sha256=None)
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(
                f"Blocked local model '{fname}': verify_gguf security audit failed ({issues})."
            )
        arch = audit.get("architecture") or ""
        native_ctx = audit.get("context_length") or 32768
        is_moe = bool(audit.get("expert_count")) or ("moe" in arch.lower())
        plan = compute_safe_launch_plan(
            hw,
            size_bytes=fpath.stat().st_size,
            native_ctx=native_ctx,
            is_moe=is_moe,
            architecture=arch,
        )
        return {
            "id": model_id,
            "name": audit.get("model_name") or fpath.stem,
            "publisher": "Local File",
            "file": fname,
            "size_bytes": fpath.stat().st_size,
            "architecture": arch,
            "is_moe": is_moe,
            "native_ctx": native_ctx,
            "source": "local",
            "local_path": str(fpath),
            "audit": audit,
            "plan": plan,
        }

    raise KeyError(f"Unknown model ID: {model_id}")
