#!/usr/bin/env python3
"""Lit les sources de content/sources.json et prépare le journal de la page Veille.

    python3 scripts/veille.py collect      lit les sources, trie et résume avec un modèle gratuit
    python3 scripts/veille.py review       montre chaque entrée ; vous publiez, modifiez ou écartez
    python3 scripts/veille.py discord      la même validation depuis Discord : envoie les brouillons et relit vos réactions
    python3 scripts/veille.py add <url> --note "..."   ajoute un lien vu ailleurs (X, Threads, Instagram)

    python3 scripts/veille.py              liste brute des nouveautés des 7 derniers jours, sans rien garder
    python3 scripts/veille.py --check      dit quelles sources ne répondent plus ou n'écrivent plus

`collect` demande OPENROUTER_API_KEY. Pour un modèle local : VEILLE_API=http://127.0.0.1:11434/v1 VEILLE_MODEL=qwen3.5:9b VEILLE_LOT=3
Les clés peuvent aussi être écrites dans results/veille/.env, qui n'entre jamais dans le repo.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import discord_veille
import journal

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
# Logiciels connus et leurs vrais comptes GitHub. Un repo du même nom ailleurs est presque toujours une copie, parfois piégée.
KNOWN = {"llamacpp": {"ggml-org"}, "koboldcpp": {"lostruins"}, "llamafile": {"mozilla-ai", "mozilla-ocho"}, "ollama": {"ollama"}, "vllm": {"vllm-project"},
         "comfyui": {"comfy-org", "comfyanonymous"}, "textgenerationwebui": {"oobabooga"}, "openwebui": {"open-webui"}, "lmstudio": {"lmstudio-ai"},
         "stablediffusioncpp": {"leejet"}, "whispercpp": {"ggml-org"}, "stablediffusionwebui": {"automatic1111"}, "exllamav3": {"turboderp-org"}, "lemonade": {"lemonade-sdk"}}
# Comptes Hugging Face d'éditeurs et de compresseurs établis, en plus de ceux de content/models.json.
TRUSTED = {"google", "qwen", "mistralai", "nvidia", "microsoft", "meta-llama", "deepseek-ai", "zai-org", "moonshotai", "black-forest-labs", "lightricks", "stabilityai",
           "openai", "ibm-granite", "coherelabs", "liquidai", "tencent", "inclusionai", "huggingfacetb", "ggml-org", "unsloth", "bartowski", "ista-daslab", "sakanaai"}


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


def plain(text: str | None, limit: int = 1500) -> str:
    """Texte d'un extrait HTML ou Markdown, sur une ligne."""
    t = html.unescape(re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>|!\[[^\]]*\]\([^)]*\)", " ", text or "", flags=re.S | re.I))
    return " ".join("".join(c if c.isprintable() else " " for c in t).split())[:limit]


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
            body = max((f.get(k, "") for k in ("description", "summary", "content", "encoded")), key=len)
            out.append({"title": clean(f.get("title")), "url": url, "date": date, "text": plain(body)})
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


def norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def impostor(full_name: str) -> bool:
    owner, _, name = full_name.lower().partition("/")
    return norm(name) in KNOWN and owner not in KNOWN[norm(name)]


def star_farms(repos: list[dict]) -> set[str]:
    """Au moins quatre repos créés le même jour avec presque autant d'étoiles : des étoiles achetées, pas un succès."""
    days: dict[str, list[dict]] = {}
    for r in repos:
        if r["stargazers_count"] >= 100:
            days.setdefault(r["created_at"][:10], []).append(r)
    out: set[str] = set()
    for group in days.values():
        group.sort(key=lambda r: r["stargazers_count"])
        for i in range(len(group) - 3):
            if group[i + 3]["stargazers_count"] - group[i]["stargazers_count"] <= 6:
                out |= {r["full_name"] for r in group[i : i + 4]}
    return out


def twins(repos: list[dict]) -> set[str]:
    """Même description chez des auteurs différents : une série de copies, comme en publient les diffuseurs de logiciels piégés."""
    by: dict[str, list[dict]] = {}
    for r in repos:
        if len(norm(r["description"] or "")) >= 30:
            by.setdefault(norm(r["description"])[:80], []).append(r)
    return {r["full_name"] for group in by.values() if len({r["full_name"].split("/")[0] for r in group}) > 1 for r in group}


def github_new(since: datetime) -> list[dict]:
    repos: dict[str, dict] = {}
    for query in ("topic:local-llm", "llama.cpp in:name,description", "gguf in:name,description", "comfyui in:name,description", '"local llm" in:name,description'):
        q = urllib.parse.urlencode({"q": f"{query} created:>={since:%Y-%m-%d} stars:>=50", "sort": "stars", "per_page": 15})
        repos.update({r["full_name"]: r for r in json.loads(get(f"https://api.github.com/search/repositories?{q}"))["items"]})
    farms = star_farms(list(repos.values())) | twins(list(repos.values()))
    return [{"title": clean(f"{r['full_name']} ({r['stargazers_count']} étoiles)"), "url": r["html_url"], "date": when(r["created_at"]), "text": plain(r["description"]),
             "alerts": ["repo récent d'un auteur inconnu : lire le code avant de le recommander"]}
            for n, r in repos.items() if not impostor(n) and n not in farms]


def daily_papers() -> list[dict]:
    rows = [r["paper"] | {"day": r["publishedAt"]} for r in json.loads(get(f"{HF}/api/daily_papers?limit=100"))]
    return [{"title": clean(p["title"]), "url": f"https://arxiv.org/abs/{p['id']}", "date": when(p["day"]), "text": plain(p.get("summary"))}
            for p in rows if (p.get("upvotes") or 0) >= 15]


def bluesky(since: datetime) -> list[dict]:
    """Seulement les messages appréciés qui renvoient vers une page : c'est elle qui nous intéresse."""
    out = {}
    for query in ("llama.cpp", '"local LLM"', "ComfyUI", '"open weights"'):
        q = urllib.parse.urlencode({"q": query, "sort": "top", "limit": 25, "since": since.strftime("%Y-%m-%dT%H:%M:%SZ")})
        for p in json.loads(get(f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?{q}"))["posts"]:
            page = (p.get("embed") or {}).get("external") or {}
            if p.get("likeCount", 0) >= 20 and str(page.get("uri", "")).startswith("https://"):
                out[page["uri"]] = {"title": clean(page.get("title") or p["record"]["text"]), "url": page["uri"], "date": when(p["indexedAt"]), "text": plain(f"{page.get('description', '')} {p['record']['text']}")}
    return list(out.values())


def model_card(item: dict, trusted: set[str]) -> dict:
    """Ajoute le début de la fiche Hugging Face : le nom seul ne dit pas ce que fait un modèle."""
    repo = item["url"].removeprefix(f"{HF}/")
    try:
        text = get(f"{HF}/{repo}/raw/main/README.md").decode("utf-8", "replace")
        item["text"] = plain(re.sub(r"\A---.*?\n---", "", text, flags=re.S))
    except OSError:
        item["text"] = ""
    if repo.split("/")[0].lower() not in trusted:
        item["alerts"] = ["auteur inconnu sur Hugging Face : vérifier avant de recommander"]
    return item


def page_text(item: dict) -> dict:
    """Certains flux ne donnent que le titre : on lit alors le début de l'article."""
    try:
        text = plain(get(item["url"]).decode("utf-8", "replace"), 40_000)
        i = text.rfind(item["title"], 0, 8000)
        item["text"] = text[max(i, 0) :][:1500]
    except OSError:
        pass
    return item


def group_releases(name: str, items: list[dict]) -> list[dict]:
    """Certains logiciels publient dix versions par jour : une seule entrée par semaine, avec ce qu'elles changent."""
    items = [i for i in items if "/releases/tag/" in i["url"]]
    if not items:
        return []
    last = items[0]
    text = " ".join(f"{i['title']} : {i.get('text', '')[: 220 if len(items) > 1 else 1500]}" for i in items)
    home = last["url"].split("/tag/")[0]
    title = f"{name} : versions {items[-1]['title'].split(':')[0]} à {last['title'].split(':')[0]}" if len(items) > 1 else f"{name} {last['title']}"
    return [{**last, "title": clean(title), "text": text[:4000], "key": f"{home}#{last['date']:%G-S%V}", "url": last["url"] if len(items) == 1 else home}]


def attempt(job):
    name, fn = job
    try:
        return name, fn(), None
    except Exception as exc:  # une source en panne ne doit pas arrêter les autres
        return name, [], clean(f"{type(exc).__name__} {exc}")


def address(url: str) -> str:
    """Même page, même clé : sans paramètre de suivi, ni barre finale."""
    u = urllib.parse.urlsplit(url)
    query = "&".join(p for p in u.query.split("&") if p and not p.startswith(("utm_", "ref=")))
    return urllib.parse.urlunsplit((u.scheme, u.netloc.lower().removeprefix("www."), u.path.rstrip("/"), query, u.fragment))


def known_urls() -> set[str]:
    return {address(e["url"]) for f in ("watch.json", "news.json") for e in journal.load(CONTENT / f, [])}


def collect(days: int) -> int:
    missing = journal.ready()
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))["sources"]
    models = json.loads((CONTENT / "models.json").read_text(encoding="utf-8"))["models"]
    trusted = TRUSTED | {f["repo"].split("/")[0].lower() for m in models for b in m["builds"] for f in b["files"]}
    jobs = [(s["name"]["fr"], lambda u=s["feed"]: parse_feed(get(u))) for s in sources if s.get("feed")]
    jobs += [("Hugging Face", lambda t=t: trending(t)) for t in TASKS]
    jobs += [("Hacker News", lambda: hacker_news(since)), ("GitHub", lambda: github_new(since)), ("Daily Papers", daily_papers), ("Bluesky", lambda: bluesky(since))]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, jobs))
    queue, seen, fresh = journal.load(journal.QUEUE, {}), known_urls(), []
    for name, items, err in results:
        if err:
            print(f"EN PANNE : {name} ({err})")
        items = [i for i in items if i["date"] and since <= i["date"] <= now + timedelta(days=1)]
        if any("/releases/tag/" in i["url"] for i in items):
            items = group_releases(name, items)
        for i in items:
            key = i.pop("key", None) or address(i["url"])
            if key in queue or address(i["url"]) in seen:
                continue
            seen.add(address(i["url"]))
            fresh.append((key, name, i))
    cards = [i for _, name, i in fresh if name == "Hugging Face"]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda i: model_card(i, trusted), cards))
        list(pool.map(page_text, [i for _, name, i in fresh if name != "Hugging Face" and len(i.get("text", "")) < 80]))
    for key, name, i in fresh:
        queue[key] = {"state": "raw", "source": name, "source_title": i["title"], "url": i["url"], "date": f"{i['date']:%Y-%m-%d}", "text": i.get("text", ""), "alerts": i.get("alerts", [])}
    journal.save(journal.QUEUE, queue)
    print(f"{len(fresh)} nouvelles entrées.")
    if missing:
        print(f"{missing}\nLes entrées sont gardées : relancez collect ensuite.")
        return 1
    journal.write_drafts(queue, keep=lambda: journal.save(journal.QUEUE, queue))
    journal.save(journal.QUEUE, queue)
    print(f"{sum(e['state'] == 'draft' for e in queue.values())} à valider : python3 scripts/veille.py review")
    return 0


def add(url: str, note: str) -> int:
    if not url.startswith("https://"):
        print("Il faut une adresse https://")
        return 1
    queue, title, text = journal.load(journal.QUEUE, {}), "", ""
    try:
        raw = get(url).decode("utf-8", "replace")
        title = clean(html.unescape((re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I) or ["", ""])[1]))
        text = plain(raw)
    except OSError as exc:
        print(f"Page illisible ({clean(str(exc))}) : seule votre note servira.")
    if not (note or title):
        print('Ajoutez ce que vous avez lu avec --note "..."')
        return 1
    queue[address(url)] = {"state": "raw", "source": urllib.parse.urlsplit(url).netloc.removeprefix("www."), "source_title": title or clean(note), "url": url,
                           "date": f"{datetime.now(timezone.utc):%Y-%m-%d}", "text": f"{journal.tidy(note, 1000)} {text}".strip(), "alerts": ["ajouté à la main"]}
    journal.save(journal.QUEUE, queue)
    print("Ajouté. Lancez collect pour le résumer, puis review.")
    return 0


def discord(then: str) -> int:
    if missing := discord_veille.ready():
        print(missing)
        return 1
    before, code = journal.load(journal.NEWS, []), 0
    try:
        published, dropped, sent = discord_veille.sync()
        print(f"{published} publiée(s), {dropped} écartée(s), {sent} envoyée(s)")
    except (discord_veille.Refused, OSError) as exc:
        print(f"Discord : {clean(str(exc))}")
        code = 1
    # Le témoin reste tant que la commande n'a pas réussi : une construction ratée sera retentée au passage suivant.
    todo = journal.QUEUE.parent / ".a-mettre-en-ligne"
    if journal.load(journal.NEWS, []) != before:
        todo.touch()
    if then and todo.exists():
        if failed := subprocess.run(then, shell=True, cwd=CONTENT.parent).returncode:
            print(f"La commande a échoué (code {failed}) : nouvel essai au prochain passage.")
            return failed
        todo.unlink()
    return code


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", choices=["collect", "review", "discord", "add"], help="sans action : liste brute")
    ap.add_argument("url", nargs="?")
    ap.add_argument("--note", default="", help="avec add : ce que dit le lien, en quelques mots")
    ap.add_argument("--puis", default="", metavar="COMMANDE", help="avec discord : à lancer quand une nouvelle vient d'être publiée")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--max", type=int, default=5, help="entrées affichées par source")
    ap.add_argument("--check", action="store_true", help="état des flux seulement")
    args = ap.parse_args()
    journal.settings()
    if args.action:
        with journal.alone():
            return {"collect": lambda: collect(args.days), "review": journal.review, "discord": lambda: discord(args.puis), "add": lambda: add(args.url or "", args.note)}[args.action]()

    now = datetime.now(timezone.utc)
    since = now - timedelta(days=args.days)
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))["sources"]
    known = known_urls()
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
        new = [i for i in items if i["date"] and i["date"] >= since and address(i["url"]) not in known]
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
