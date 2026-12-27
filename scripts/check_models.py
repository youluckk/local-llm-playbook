#!/usr/bin/env python3
"""Compare les tailles de content/models.json à celles de Hugging Face. --write les met à jour."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from veille import CONTENT, HF, get

PATH = CONTENT / "models.json"


def sizes(repo: str) -> dict[str, int]:
    return {f["path"]: f["size"] for f in json.loads(get(f"{HF}/api/models/{repo}/tree/main?recursive=true")) if f["type"] == "file"}


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    files = [f for m in data["models"] for f in m["files"]]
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
    if "--write" in sys.argv:
        PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(data['models'])} modèles, {len(files)} fichiers, {errors} erreur(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
