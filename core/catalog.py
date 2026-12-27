"""Checksum-pinned GGUF catalog and model discovery across folders."""

from __future__ import annotations

import functools
import json
import os
import time
from pathlib import Path
from typing import Any

import verify_gguf
from core.hardware import compute_safe_launch_plan

# Every entry is pinned to an exact HF commit,
# exact LFS SHA-256, and stream-verified clean via verify_gguf.py (including companion LoRAs & MTP drafters).
VERIFIED_CATALOG: list[dict[str, Any]] = [
    {
        "id": "gemma-4-e2b",
        "name": "Gemma 4 E2B",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-4-E2B-it-GGUF",
        "commit": "2a8538c2e2d4687953a86c422c7c623cfd022880",
        "file": "gemma-4-E2B-it-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-4-E2B-it-GGUF/resolve/2a8538c2e2d4687953a86c422c7c623cfd022880/gemma-4-E2B-it-Q4_0.gguf",
        "size_bytes": 2841481184,
        "sha256": "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52",
        "quant": "Q4_0",
        "params": "Gemma 4 Edge",
        "architecture": "gemma4",
        "is_moe": False,
        "native_ctx": 131072,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "features": ["speculative_mtp", "sliding_window"],
        "drafter": {
            "name": "MTP Drafter (56 MiB)",
            "file": "mtp-gemma-4-E2B-it-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/gemma-4-E2B-it-GGUF/resolve/2a8538c2e2d4687953a86c422c7c623cfd022880/mtp-gemma-4-E2B-it-Q4_0.gguf",
            "size_bytes": 59235872,
            "sha256": "718d3a44057924d5840c65a0aeedf7929366adeeda92a2006955ccabaf645ef4",
        },
        "verified_date": "2026-12-25",
        "description_en": "A small Google model meant for laptops and PCs without a large card.",
        "description_fr": "Un petit modèle de Google, prévu pour les portables et les PC sans grosse carte.",
    },
    {
        "id": "qwen3.5-4b",
        "name": "Qwen3.5 4B",
        "publisher": "Qwen (ggml-org)",
        "repo": "ggml-org/Qwen3.5-4B-GGUF",
        "commit": "8d43d974efc48399cb58957ad49c8b26bf5a109c",
        "file": "Qwen3.5-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d974efc48399cb58957ad49c8b26bf5a109c/Qwen3.5-4B-Q4_K_M.gguf",
        "size_bytes": 3032091584,
        "sha256": "217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14",
        "quant": "Q4_K_M",
        "params": "4B",
        "architecture": "qwen35",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g"],
        "features": ["speculative_mtp", "speculative_ngram"],
        "drafter": {
            "name": "MTP Drafter (416 MiB)",
            "file": "mtp-Qwen3.5-4B-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d974efc48399cb58957ad49c8b26bf5a109c/mtp-Qwen3.5-4B-Q4_0.gguf",
            "size_bytes": 436417984,
            "sha256": "ed8be990c89a87df4bfa09201707802fb0a59308ce10cda664a820ee352e71df",
        },
        "verified_date": "2026-12-25",
        "description_en": "A small general-purpose model. A good first download to see how it all works.",
        "description_fr": "Un petit modèle polyvalent. Un bon premier téléchargement pour voir comment tout marche.",
    },
    {
        "id": "nemotron-3-nano-4b",
        "name": "Nemotron 3 Nano 4B",
        "publisher": "NVIDIA",
        "repo": "nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF",
        "commit": "ba223d14e45525f7fae81db77ea8cabeb2fc6c25",
        "file": "NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "url": "https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF/resolve/ba223d14e45525f7fae81db77ea8cabeb2fc6c25/NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf",
        "size_bytes": 2837072864,
        "sha256": "be5d9a656a51922f24f1f09a759cebb694e1f5d9728bf0ef9f8c972c5a0b5ef2",
        "quant": "Q4_K_M",
        "params": "4B Hybrid",
        "architecture": "nemotron_h",
        "is_moe": False,
        "native_ctx": 1048576,
        "min_tier": "cpu_entry",
        "recommended_tiers": ["cpu_entry", "entry_8g", "mid_12g"],
        "features": ["hybrid_mamba", "speculative_ngram"],
        "verified_date": "2026-12-25",
        "description_en": "A small NVIDIA model whose memory grows little with long texts.",
        "description_fr": "Un petit modèle de NVIDIA dont la mémoire grandit peu avec les longs textes.",
    },
    {
        "id": "muse-glimmer-1.5-30b",
        "name": "Muse Glimmer 1.5 30B",
        "publisher": "Meta / AtomicChat",
        "repo": "AtomicChat/Muse-Glimmer-1.5-30B-GGUF",
        "commit": "be525b363f07782fd30093f0cae6fe6dae9cee9d",
        "file": "Muse-Glimmer-1.5-30B-IQ3_XXS.gguf",
        "url": "https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF/resolve/be525b363f07782fd30093f0cae6fe6dae9cee9d/Muse-Glimmer-1.5-30B-IQ3_XXS.gguf",
        "size_bytes": 11142406176,
        "sha256": "53393fa7715f5e9b02cc9a0e6fddbb0d2ee751bfe32563ebb28d2c0796e1f7ff",
        "quant": "IQ3_XXS",
        "params": "30B Dense",
        "architecture": "muse-glimmer",
        "is_moe": False,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["micro_lora", "sliding_window", "dynamic_quant"],
        "lora": {
            "name": "Uncensored Micro-LoRA (rank-1, 8.6 MiB)",
            "file": "Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf",
            "repo": "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF",
            "commit": "e7a89419e5ef0e888720dd2eca9c7e76fdbfb9a2",
            "url": "https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/resolve/e7a89419e5ef0e888720dd2eca9c7e76fdbfb9a2/Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf",
            "size_bytes": 8624800,
            "sha256": "1afe795017403bdf4c4477d555c5334e3a68da3682043f3b2a2dce2d677ef6b1",
            "default_scale": 1.1,
        },
        "verified_date": "2026-12-25",
        "description_en": "Our favourite for making web pages. It just fits in 12 GB. A small optional file removes its refusals.",
        "description_fr": "Notre préféré pour créer des pages web. Il tient tout juste dans 12 Go. Un petit fichier en option retire ses refus.",
    },
    {
        "id": "gemma-4-26b-a4b",
        "name": "Gemma 4 26B",
        "publisher": "Google (ggml-org)",
        "repo": "ggml-org/gemma-4-26B-A4B-it-GGUF",
        "commit": "1ca99aae748b4b01f609fa51eb23682ee5f00b85",
        "file": "gemma-4-26B-A4B-it-Q4_0.gguf",
        "url": "https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/resolve/1ca99aae748b4b01f609fa51eb23682ee5f00b85/gemma-4-26B-A4B-it-Q4_0.gguf",
        "size_bytes": 14618145824,
        "sha256": "d208665ab1cd3a69f7a9a4bc59430e8448c8093d9b06334f566ac59d6d504a03",
        "quant": "Q4_0",
        "params": "26B MoE (4B active)",
        "architecture": "gemma4",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 262144,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["moe", "speculative_mtp"],
        "drafter": {
            "name": "MTP Drafter (240 MiB)",
            "file": "mtp-gemma-4-26B-A4B-it-Q4_0.gguf",
            "url": "https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/resolve/1ca99aae748b4b01f609fa51eb23682ee5f00b85/mtp-gemma-4-26B-A4B-it-Q4_0.gguf",
            "size_bytes": 251939520,
            "sha256": "e00b0ce326d03d8f6f6972ad2320fe90b6ff25a3da5fc51bec15efe283052aa2",
        },
        "verified_date": "2026-12-25",
        "description_en": "Large on disk, but only uses part of itself for each word. It therefore copes with spilling over.",
        "description_fr": "Gros sur le disque, mais n’active qu’une partie de lui-même à chaque mot. Il supporte donc de déborder.",
    },
    {
        "id": "nemotron-cascade-3-heretic",
        "name": "Nemotron Cascade-3 30B Heretic",
        "publisher": "NVIDIA / synthetic0x",
        "repo": "synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF",
        "commit": "7f8e0574184b722c7dd04986222f0268d2d85e4b",
        "file": "Nemotron-Labs-Cascade-3-30B-A3B-Heretic-IQ4_NL_L.gguf",
        "url": "https://huggingface.co/synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF/resolve/7f8e0574184b722c7dd04986222f0268d2d85e4b/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-IQ4_NL_L.gguf",
        "size_bytes": 18898099392,
        "sha256": "18b5e2754d1c4cca325fff3f2c5fb997b26a4d7e8dca5b94c4160641b0c630cb",
        "quant": "IQ4_NL_L",
        "params": "30B MoE (3B active)",
        "architecture": "nemotron_h_moe",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["hybrid_mamba", "moe", "abliterated", "dynamic_quant", "speculative_ngram"],
        "default_spec_mode": "ngram",
        "verified_date": "2026-12-25",
        "description_en": "Our pick for coding and very long documents. A version modified to stop refusing.",
        "description_fr": "Notre choix pour coder et lire de très longs documents. Version modifiée pour ne plus refuser.",
    },
    {
        "id": "qwen3.8-27b",
        "name": "Qwen3.8 27B",
        "publisher": "Qwen (ggml-org)",
        "repo": "ggml-org/Qwen3.8-27B-GGUF",
        "commit": "04022f64f79dd60cc01a1916a0021683f6bf5a06",
        "file": "Qwen3.8-27B-Q4_K_M.gguf",
        "url": "https://huggingface.co/ggml-org/Qwen3.8-27B-GGUF/resolve/04022f64f79dd60cc01a1916a0021683f6bf5a06/Qwen3.8-27B-Q4_K_M.gguf",
        "size_bytes": 19403678976,
        "sha256": "53c76c79094c8f908c185c12a7b341454be014f18bf43f140c4589890657c8cb",
        "quant": "Q4_K_M",
        "params": "27B Dense",
        "architecture": "qwen35",
        "is_moe": False,
        "native_ctx": 262144,
        "min_tier": "high_24g",
        "recommended_tiers": ["high_24g"],
        "features": ["speculative_ngram", "dynamic_quant"],
        "verified_date": "2026-12-25",
        "description_en": "Uses all its parameters for every word. Best kept for cards where it fits whole.",
        "description_fr": "Utilise tous ses paramètres à chaque mot. À réserver aux cartes où il tient en entier.",
    },
    {
        "id": "qwen4-35b-a3b",
        "name": "Qwen4 35B-A3B",
        "publisher": "Qwen / Unsloth",
        "repo": "unsloth/Qwen4-35B-A3B-GGUF",
        "commit": "3260a77d6f04ad2a5b227b1915b6a1d148140fad",
        "file": "Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf",
        "url": "https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf",
        "size_bytes": 17214963808,
        "total_size_bytes": 28735222048,
        "sha256": "baf836c679dd4613b4a91948a70e9aa7ca7ce4f5195083f9e46b60b6c0cd9f30",
        "extra_files": [
            {
                "file": "Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf",
                "url": "https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf",
                "size_bytes": 11520258240,
                "sha256": "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4",
            }
        ],
        "extra_engine_args": ["-ot", r"per_layer_token_embd\.weight=CPU"],
        "quant": "UD-IQ3_XXS",
        "params": "35B MoE (3B active)",
        "architecture": "qwen4exp",
        "is_moe": True,
        "experts": 128,
        "native_ctx": 1048576,
        "min_tier": "mid_12g",
        "recommended_tiers": ["mid_12g", "high_24g"],
        "features": ["moe", "dynamic_quant", "engram_offload", "micro_lora"],
        "lora": {
            "name": "Uncensored LoRA (rank-28, 102 MiB)",
            "file": "Qwen4-35B-A3B-Uncensored-LoRA.gguf",
            "repo": "AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF",
            "commit": "15a106ab34b68be0f4198355b9292c4d92fa9a3b",
            "url": "https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/resolve/15a106ab34b68be0f4198355b9292c4d92fa9a3b/Qwen4-35B-A3B-Uncensored-LoRA.gguf",
            "size_bytes": 107287392,
            "sha256": "d9f44af775ba702c6f4ca89febedff25b2823865fab25c85a33622df9ffc9042",
            "default_scale": 1.0,
        },
        "verified_date": "2026-12-25",
        "description_en": "Fast despite its size, as long as you have enough RAM.",
        "description_fr": "Rapide malgré sa taille, à condition d’avoir assez de RAM.",
    },
]

CATALOG_BY_ID: dict[str, dict[str, Any]] = {m["id"]: m for m in VERIFIED_CATALOG}
CATALOG_BY_FILE: dict[str, dict[str, Any]] = {}
AUXILIARY_CATALOG_FILES: set[str] = set()
for _m in VERIFIED_CATALOG:
    CATALOG_BY_FILE[_m["file"]] = _m
    for _ef in _m.get("extra_files") or []:
        AUXILIARY_CATALOG_FILES.add(_ef["file"])
    if _m.get("lora"):
        AUXILIARY_CATALOG_FILES.add(_m["lora"]["file"])
    if _m.get("drafter"):
        AUXILIARY_CATALOG_FILES.add(_m["drafter"]["file"])


# ------------------------------------------------------------------
# Persistent Multi-Folder Configuration (playbook_config.json)
# ------------------------------------------------------------------
def _config_path(root_dir: Path) -> Path:
    return root_dir / "playbook_config.json"


def load_playbook_config(root_dir: Path) -> dict[str, Any]:
    p = _config_path(root_dir)
    cfg: dict[str, Any] = {"extra_model_dirs": []}
    if p.is_file():
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    # Support env var PLAYBOOK_MODELS_DIR (colon-separated) without clobbering saved config
    env_dirs = [d.strip() for d in os.environ.get("PLAYBOOK_MODELS_DIR", "").split(os.pathsep) if d.strip()]
    merged: list[str] = []
    for d in list(cfg.get("extra_model_dirs") or []) + env_dirs:
        norm = str(Path(os.path.expanduser(d)).resolve())
        if norm not in merged:
            merged.append(norm)
    cfg["extra_model_dirs"] = merged
    return cfg


def save_playbook_config(root_dir: Path, cfg: dict[str, Any]) -> None:
    _config_path(root_dir).write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def add_extra_model_dir(root_dir: Path, dir_path: str) -> dict[str, Any]:
    p = Path(os.path.expanduser(dir_path.strip())).resolve()
    if not p.is_dir():
        raise FileNotFoundError(f"Directory does not exist: {p}")
    default_dir = (root_dir / "models").resolve()
    cfg = load_playbook_config(root_dir)
    if p != default_dir and str(p) not in cfg["extra_model_dirs"]:
        cfg["extra_model_dirs"].append(str(p))
        save_playbook_config(root_dir, cfg)
    return get_model_folders_info(root_dir)


def remove_extra_model_dir(root_dir: Path, dir_path: str) -> dict[str, Any]:
    target = str(Path(os.path.expanduser(dir_path.strip())).resolve())
    cfg = load_playbook_config(root_dir)
    cfg["extra_model_dirs"] = [d for d in cfg["extra_model_dirs"] if str(Path(d).resolve()) != target]
    save_playbook_config(root_dir, cfg)
    return get_model_folders_info(root_dir)


def get_model_dirs(root_dir: Path, extra_override: list[Path] | None = None) -> list[Path]:
    """Return ordered list of model directories: default `root_dir/models` first, then linked external folders."""
    default_dir = (root_dir / "models").resolve()
    default_dir.mkdir(parents=True, exist_ok=True)
    dirs: list[Path] = [default_dir]
    cfg = load_playbook_config(root_dir)
    for d in cfg.get("extra_model_dirs") or []:
        p = Path(d)
        if p.is_dir() and p.resolve() not in dirs:
            dirs.append(p.resolve())
    for p in extra_override or []:
        if p.is_dir() and p.resolve() not in dirs:
            dirs.append(p.resolve())
    return dirs


def get_model_folders_info(root_dir: Path) -> dict[str, Any]:
    default_dir = (root_dir / "models").resolve()
    dirs = get_model_dirs(root_dir)
    folders = []
    for d in dirs:
        count = sum(1 for f in d.glob("*.gguf") if not any(k in f.name.lower() for k in ("mmproj", "lora", "imatrix", "mtp-", "dflash", "00002-of")))
        folders.append(
            {
                "path": str(d),
                "is_default": d == default_dir,
                "read_only": d != default_dir,
                "gguf_count": count,
            }
        )
    return {"default_dir": str(default_dir), "folders": folders}


def _find_file_across_dirs(filename: str, dirs: list[Path]) -> tuple[Path | None, bool]:
    """Return (path, is_external) for the first directory containing `filename`."""
    default_dir = dirs[0]
    for d in dirs:
        cand = d / filename
        if cand.is_file():
            return cand, (d != default_dir)
    return None, False


# ------------------------------------------------------------------
# Audit Cache (always stored in Playbook's own models/.audit_cache.json)
# ------------------------------------------------------------------
def _load_audit_cache(cache_dir: Path) -> dict[str, Any]:
    p = cache_dir / ".audit_cache.json"
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _cache_key(file_path: Path) -> str:
    return str(file_path.resolve())


def save_audit_cache_entry(cache_dir: Path, filename: str, file_path: Path, report: dict[str, Any]) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = _load_audit_cache(cache_dir)
    st = file_path.stat()
    rec = {
        "filename": filename,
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
    cache[_cache_key(file_path)] = rec
    (cache_dir / ".audit_cache.json").write_text(json.dumps(cache, indent=2), encoding="utf-8")


def get_cached_audit(cache_dir: Path, filename: str, file_path: Path) -> dict[str, Any] | None:
    if not file_path.is_file():
        return None
    cache = _load_audit_cache(cache_dir)
    entry = cache.get(_cache_key(file_path)) or cache.get(filename)
    if not entry:
        return None
    st = file_path.stat()
    if entry.get("size") == st.st_size and entry.get("mtime_ns") == st.st_mtime_ns:
        return entry
    return None


def verify_model_file(
    cache_dir: Path,
    file_path: Path,
    expected_sha256: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    filename = file_path.name
    if not force:
        cached = get_cached_audit(cache_dir, filename, file_path)
        if cached and (expected_sha256 is None or (cached.get("sha256") or "").lower() == expected_sha256.lower()):
            return cached
    report = verify_gguf.audit_gguf_dict(str(file_path), expected_sha256=expected_sha256, skip_sha256=False)
    save_audit_cache_entry(cache_dir, filename, file_path, report)
    return get_cached_audit(cache_dir, filename, file_path) or report


# Modèles qui classent du texte au lieu d'écrire : ni chat ni benchmark possible dans le labo.
NON_CHAT_ARCHS = {"bert", "modern-bert", "nomic-bert", "jina-bert-v2", "t5encoder"}


@functools.lru_cache(maxsize=256)
def _header_arch(path: str, _size: int, _mtime_ns: int) -> str:
    try:
        return verify_gguf.audit_gguf_dict(path, expected_sha256=None, skip_sha256=True).get("architecture") or ""
    except Exception:
        return ""


def _is_auxiliary_gguf(fname: str) -> bool:
    low = fname.lower()
    if fname in AUXILIARY_CATALOG_FILES:
        return True
    if any(k in low for k in ("mmproj", "lora", "imatrix", "dflash", "dspark", "eagle3")):
        return True
    if low.startswith("mtp-"):
        return True
    if "-0000" in low and "-00001-of-" not in low:
        return True
    return False


def list_models_for_hardware(
    models_dir: Path,
    hw: dict[str, Any],
    root_dir: Path | None = None,
    extra_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Return curated bleeding-edge catalog + local/external GGUF discovery with feature info & fit plans."""
    models_dir.mkdir(parents=True, exist_ok=True)
    if root_dir is not None:
        dirs = get_model_dirs(root_dir, extra_override=extra_dirs)
    else:
        dirs = [models_dir.resolve()] + [p.resolve() for p in (extra_dirs or []) if p.is_dir()]

    tier_id = hw["tier"]["id"]
    catalog_items = []

    for entry in VERIFIED_CATALOG:
        fpath, is_ext = _find_file_across_dirs(entry["file"], dirs)
        installed = fpath is not None
        # For split models (like Qwen4), verify all required shards exist in the same folder
        missing_shards: list[str] = []
        if installed and entry.get("extra_files"):
            assert fpath is not None
            for ef in entry["extra_files"]:
                if not (fpath.parent / ef["file"]).is_file():
                    missing_shards.append(ef["file"])
            if missing_shards:
                installed = False

        audit = get_cached_audit(models_dir, entry["file"], fpath) if (installed and fpath) else None

        # Check optional companion LoRA & MTP drafter across all linked folders!
        lora_info = None
        if entry.get("lora"):
            lp, l_ext = _find_file_across_dirs(entry["lora"]["file"], dirs)
            lora_info = {
                **entry["lora"],
                "installed": lp is not None,
                "local_path": str(lp) if lp else None,
                "is_external": l_ext,
                "size_mib": round(entry["lora"]["size_bytes"] / (1024 * 1024), 1),
            }

        drafter_info = None
        if entry.get("drafter"):
            dp, d_ext = _find_file_across_dirs(entry["drafter"]["file"], dirs)
            drafter_info = {
                **entry["drafter"],
                "installed": dp is not None,
                "local_path": str(dp) if dp else None,
                "is_external": d_ext,
                "size_mib": round(entry["drafter"]["size_bytes"] / (1024 * 1024), 1),
            }

        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
            spec_mode=entry.get("default_spec_mode", "none"),
            extra_engine_args=entry.get("extra_engine_args"),
        )
        display_bytes = entry.get("total_size_bytes") or entry["size_bytes"]
        catalog_items.append(
            {
                **entry,
                "source": "catalog",
                "chat": True,
                "size_gib": round(display_bytes / (1024**3), 2),
                "installed": installed,
                "is_external": is_ext if installed else False,
                "folder": str(fpath.parent) if (installed and fpath) else None,
                "local_path": str(fpath) if (installed and fpath) else None,
                "missing_shards": missing_shards,
                "audit": audit,
                "lora": lora_info,
                "drafter": drafter_info,
                "recommended_for_pc": tier_id in entry["recommended_tiers"],
                "plan": plan,
            }
        )

    # Scan default + linked external folders for any extra user .gguf files
    local_custom: list[dict[str, Any]] = []
    seen_files: set[str] = set()
    default_resolved = dirs[0]
    for d in dirs:
        is_ext = d != default_resolved
        for fpath in sorted(d.glob("*.gguf")):
            if fpath.name in CATALOG_BY_FILE or _is_auxiliary_gguf(fpath.name):
                continue
            if fpath.name in seen_files:
                continue
            seen_files.add(fpath.name)
            st = fpath.stat()
            size = st.st_size
            audit = get_cached_audit(models_dir, fpath.name, fpath)
            arch = (audit or {}).get("architecture") or _header_arch(str(fpath), size, st.st_mtime_ns)
            native_ctx = (audit or {}).get("context_length") or 32768
            is_moe = bool((audit or {}).get("expert_count")) or ("moe" in arch.lower()) or ("a3b" in fpath.name.lower())
            plan = compute_safe_launch_plan(hw, size_bytes=size, native_ctx=native_ctx, is_moe=is_moe, architecture=arch)
            local_custom.append(
                {
                    "id": f"local:{fpath.name}",
                    "name": fpath.stem,
                    "publisher": "Linked Folder" if is_ext else "Local File",
                    "file": fpath.name,
                    "size_bytes": size,
                    "size_gib": round(size / (1024**3), 2),
                    "architecture": arch or "",
                    "is_moe": is_moe,
                    "native_ctx": native_ctx,
                    "features": (["moe"] if is_moe else []) + (["hybrid_mamba"] if "nemotron" in arch.lower() else []),
                    "source": "local",
                    "chat": arch not in NON_CHAT_ARCHS,
                    "installed": True,
                    "is_external": is_ext,
                    "folder": str(d),
                    "local_path": str(fpath),
                    "audit": audit,
                    "lora": None,
                    "drafter": None,
                    "plan": plan,
                }
            )

    return {
        "tier": hw["tier"],
        "folders": get_model_folders_info(root_dir)["folders"] if root_dir else [{"path": str(default_resolved), "is_default": True, "read_only": False, "gguf_count": len(local_custom)}],
        "catalog": catalog_items,
        "local_custom": local_custom,
    }


def resolve_model_record(
    model_id: str,
    models_dir: Path,
    hw: dict[str, Any],
    root_dir: Path | None = None,
    extra_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    """Resolve a verified catalog model or `local:<filename>` across default + linked model dirs and enforce verify_gguf."""
    if root_dir is not None:
        dirs = get_model_dirs(root_dir, extra_override=extra_dirs)
    else:
        dirs = [models_dir.resolve()] + [p.resolve() for p in (extra_dirs or []) if p.is_dir()]

    if model_id in CATALOG_BY_ID:
        entry = CATALOG_BY_ID[model_id]
        fpath, is_ext = _find_file_across_dirs(entry["file"], dirs)
        if not fpath:
            raise FileNotFoundError(f"Model '{model_id}' is not installed in models/ or any linked folder.")
        audit = verify_model_file(models_dir, fpath, expected_sha256=entry["sha256"])
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(f"Blocked model '{model_id}': verify_gguf security audit failed ({issues}).")

        # Verify companion shards if split model
        for ef in entry.get("extra_files") or []:
            sp = fpath.parent / ef["file"]
            if not sp.is_file():
                raise FileNotFoundError(f"Missing required model shard: {sp}")
            saudit = verify_model_file(models_dir, sp, expected_sha256=ef["sha256"])
            if not saudit.get("passed"):
                raise PermissionError(f"Blocked shard '{ef['file']}': " + "; ".join(saudit.get("issues") or []))

        # Resolve optional companion LoRA & drafter paths if installed
        lora_rec = None
        if entry.get("lora"):
            lp, _ = _find_file_across_dirs(entry["lora"]["file"], dirs)
            if lp:
                laud = verify_model_file(models_dir, lp, expected_sha256=entry["lora"]["sha256"])
                if laud.get("passed"):
                    lora_rec = {**entry["lora"], "local_path": str(lp)}

        drafter_rec = None
        if entry.get("drafter"):
            dp, _ = _find_file_across_dirs(entry["drafter"]["file"], dirs)
            if dp:
                daud = verify_model_file(models_dir, dp, expected_sha256=entry["drafter"]["sha256"])
                if daud.get("passed"):
                    drafter_rec = {**entry["drafter"], "local_path": str(dp)}

        plan = compute_safe_launch_plan(
            hw,
            size_bytes=entry["size_bytes"],
            native_ctx=entry["native_ctx"],
            is_moe=entry["is_moe"],
            architecture=entry["architecture"],
            spec_mode=entry.get("default_spec_mode", "none"),
            extra_engine_args=entry.get("extra_engine_args"),
        )
        return {
            **entry,
            "source": "catalog",
            "is_external": is_ext,
            "local_path": str(fpath),
            "lora_resolved": lora_rec,
            "drafter_resolved": drafter_rec,
            "audit": audit,
            "plan": plan,
        }

    if model_id.startswith("local:"):
        raw_name = model_id.split("local:", 1)[1]
        fname = os.path.basename(raw_name)
        if not fname or fname != raw_name or fname in (".", ".."):
            raise FileNotFoundError(f"Invalid local GGUF filename: {raw_name}")
        fpath, is_ext = _find_file_across_dirs(fname, dirs)
        if not fpath:
            raise FileNotFoundError(f"Local GGUF file not found in models/ or linked folders: {fname}")
        audit = verify_model_file(models_dir, fpath, expected_sha256=None)
        if not audit.get("passed"):
            issues = "; ".join(audit.get("issues") or ["Security check failed"])
            raise PermissionError(f"Blocked local model '{fname}': verify_gguf security audit failed ({issues}).")
        arch = audit.get("architecture") or ""
        native_ctx = audit.get("context_length") or 32768
        is_moe = bool(audit.get("expert_count")) or ("moe" in arch.lower())
        plan = compute_safe_launch_plan(
            hw, size_bytes=fpath.stat().st_size, native_ctx=native_ctx, is_moe=is_moe, architecture=arch
        )
        return {
            "id": model_id,
            "name": fpath.stem,
            "publisher": "Linked Folder" if is_ext else "Local File",
            "file": fname,
            "size_bytes": fpath.stat().st_size,
            "architecture": arch,
            "is_moe": is_moe,
            "native_ctx": native_ctx,
            "source": "local",
            "is_external": is_ext,
            "local_path": str(fpath),
            "lora_resolved": None,
            "drafter_resolved": None,
            "audit": audit,
            "plan": plan,
        }

    raise KeyError(f"Unknown model ID: {model_id}")
