"""Liste les fichiers GGUF d'un repo Hugging Face, avec leur empreinte et leur compatibilité avec ce PC."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any

from core.hardware import compute_safe_launch_plan

USER_AGENT = "local-llm-playbook/1.0"
REPO_RE = re.compile(r"^[A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*$")


def clean_repo_id(text: str) -> str:
    """Accepte « auteur/modele » ou l'adresse complète de la page."""
    repo = re.sub(r"^https?://(?:www\.)?(?:huggingface\.co|hf\.co)/", "", text.strip())
    repo = "/".join(repo.split("?")[0].split("#")[0].strip("/").split("/")[:2])
    if not REPO_RE.match(repo) or ".." in repo:
        raise ValueError("Expected a Hugging Face repository such as unsloth/Qwen3.5-4B-GGUF.")
    return repo


def _get_json(url: str, timeout: float = 12.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def inspect_hf_repo_ggufs(repo: str, hw: dict[str, Any]) -> dict[str, Any]:
    """List downloadable .gguf files inside a Hugging Face repo with official LFS SHA-256 and live PC fit badges."""
    clean_repo = clean_repo_id(repo)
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
                        # Un modèle coupé en plusieurs fichiers ne se télécharge pas encore depuis ce champ.
                        "split": bool(re.search(r"-\d{5}-of-\d{5}\.gguf$", p)),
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
