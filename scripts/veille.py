#!/usr/bin/env python3
"""Lit les sources de content/sources.json et liste ce qui est nouveau.

    python3 scripts/veille.py              nouveautés des 7 derniers jours
    python3 scripts/veille.py --days 2
    python3 scripts/veille.py --check      dit quelles sources ne répondent plus ou n'écrivent plus
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

CONTENT = Path(__file__).resolve().parent.parent / "content"
AGENT = "Mozilla/5.0 (compatible; feed-reader/1.0)"
HF = "https://huggingface.co"
# Types de modèles suivis sur Hugging Face, au-delà du texte.
TASKS = {
    "text-generation": "texte", "image-text-to-text": "texte et image", "text-to-image": "image", "image-to-image": "retouche d'image",
    "image-to-video": "vidéo", "text-to-speech": "voix", "automatic-speech-recognition": "transcription",
    "text-to-audio": "musique et sons", "image-to-3d": "3D", "text-classification": "décision et tri",
}
MAX_BYTES = 8_000_000


def get(url: str, agent: str = AGENT) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": agent})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(MAX_BYTES)


def when(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        d = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        try:
            d = parsedate_to_datetime(text.strip())
        except (ValueError, TypeError):
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def clean(text: str | None) -> str:
    """Titre sur une ligne, sans caractère de contrôle : il vient d'un site tiers et finit dans un terminal."""
    return " ".join("".join(c if c.isprintable() else " " for c in text or "").split())[:140]


def parse_feed(data: bytes) -> list[dict]:
    """RSS et Atom. Les flux qui déclarent des entités XML sont refusés."""
    if b"<!ENTITY" in data:
        raise ValueError("entités XML refusées")
    out = []
    for node in ET.fromstring(data.strip()).iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        f: dict[str, str] = {}
        for c in node:
            tag = c.tag.rsplit("}", 1)[-1]
            if tag == "link" and c.get("href"):
                if c.get("rel", "alternate") == "alternate":
                    f["link"] = c.get("href", "")
            elif c.text and tag not in f:
                f[tag] = c.text
        url = f.get("link", "").strip()
        date = when(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))
        if url.startswith(("https://", "http://")) and date:
            out.append({"title": clean(f.get("title")), "url": url, "date": date})
    return sorted(out, key=lambda e: e["date"], reverse=True)


def trending(task: str) -> list[dict]:
    q = urllib.parse.urlencode({"pipeline_tag": task, "sort": "trendingScore", "limit": 20})
    return [{"title": clean(f"{m['id']} ({m.get('likes', 0)} j'aime)"), "url": f"{HF}/{m['id']}", "date": when(m.get("createdAt"))}
            for m in json.loads(get(f"{HF}/api/models?{q}"))]


def hacker_news(since: datetime) -> list[dict]:
    seen: dict[str, dict] = {}
    for query in ("llama.cpp", "local LLM", "open weights", "ComfyUI"):
        q = urllib.parse.urlencode({"query": f'"{query}"', "tags": "story", "hitsPerPage": 20,
                                    "numericFilters": f"points>30,created_at_i>{int(since.timestamp())}"})
        for h in json.loads(get(f"https://hn.algolia.com/api/v1/search_by_date?{q}"))["hits"]:
            url = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
            seen[h["objectID"]] = {"title": clean(f"{h['title']} ({h['points']} points)"), "url": url, "date": when(h["created_at"])}
    return sorted(seen.values(), key=lambda e: e["date"], reverse=True)


def attempt(job):
    name, fn = job
    try:
        return name, fn(), None
    except Exception as exc:  # une source en panne ne doit pas arrêter les autres
        return name, [], clean(f"{type(exc).__name__} {exc}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--max", type=int, default=5, help="entrées affichées par source")
    ap.add_argument("--check", action="store_true", help="état des flux seulement")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    since = now - timedelta(days=args.days)
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))["sources"]
    known = {e["url"].rstrip("/") for e in json.loads((CONTENT / "watch.json").read_text(encoding="utf-8"))}
    jobs = [(s["name"]["fr"], lambda u=s["feed"]: parse_feed(get(u))) for s in sources if s.get("feed")]
    if not args.check:
        jobs = [(f"Hugging Face, {label}", lambda t=t: trending(t)) for t, label in TASKS.items()] + jobs
        jobs.append(("Hacker News", lambda: hacker_news(since)))
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, jobs))

    failed = [(n, err) for n, _, err in results if err]
    if args.check:
        for name, items, err in results:
            age = (now - items[0]["date"]).days if items else None
            state = f"EN PANNE  {err}" if err else "VIDE" if age is None else f"SILENCE   {age} jours" if age > 60 else f"ok        {max(age, 0)} j"
            print(f"{state:<14} {name}")
        return 1 if failed else 0

    for name, items, _ in results:
        new = [i for i in items if i["date"] and i["date"] >= since and i["url"].rstrip("/") not in known]
        if new:
            print(f"\n## {name}")
            for i in new[: args.max]:
                print(f"- {i['date']:%Y-%m-%d}  {i['title']}\n  {i['url']}")
            if len(new) > args.max:
                print(f"  (+{len(new) - args.max} autres)")
    for name, err in failed:
        print(f"\nEN PANNE : {name} ({err})")
    manual = [s for s in sources if s["channel"] in ("x", "reddit")]
    print(f"\nÀ ouvrir soi-même (X et Reddit bloquent la lecture automatique) : {', '.join(s['name']['fr'] for s in manual)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
