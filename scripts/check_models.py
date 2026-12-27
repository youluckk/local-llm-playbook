#!/usr/bin/env python3
"""Vérifie content/models.json sur Hugging Face : tailles des fichiers et tags des commandes. --write met les tailles à jour."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from veille import CONTENT, HF, get

PATH = CONTENT / "models.json"


def sizes(repo: str) -> dict[str, int]:
    return {f["path"]: f["size"] for f in json.loads(get(f"{HF}/api/models/{repo}/tree/main?recursive=true")) if f["type"] == "file"}


def tag_ok(repo: str, tag: str) -> bool:
    """Le tag donné à `llama cli -hf` ou `ollama run` existe-t-il ? Hugging Face le résout à cette adresse."""
    try:
        return b"ggufFile" in get(f"{HF}/v2/{repo}/manifests/{tag}", agent="llama-cpp")
    except OSError:
        return False


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    builds = [(m, b) for m in data["models"] for b in m["builds"]]
    files = [f for _, b in builds for f in b["files"]]
    repos = sorted({f["repo"] for f in files})
    with ThreadPoolExecutor(6) as pool:
        remote = dict(zip(repos, pool.map(sizes, repos)))
    errors = 0
    for f in files:
        real = remote[f["repo"]].get(f["path"])
        if real is None:
            errors += 1
            print(f"ABSENT   {f['repo']}/{f['path']}")
        elif real != f.get("bytes"):
            if "--write" in sys.argv:
                f["bytes"] = real
            else:
                errors += 1
                print(f"TAILLE   {f['repo']}/{f['path']} : {f.get('bytes')} publié, {real} en ligne")
    tags = sorted({(b["files"][0]["repo"], b["tag"]) for _, b in builds if b.get("tag")})
    with ThreadPoolExecutor(6) as pool:
        for (repo, tag), ok in zip(tags, pool.map(lambda x: tag_ok(*x), tags)):
            if not ok:
                errors += 1
                print(f"TAG      {repo}:{tag} introuvable")
    if "--write" in sys.argv:
        PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(data['models'])} modèles, {len(files)} fichiers, {len(tags)} commandes, {errors} erreur(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
