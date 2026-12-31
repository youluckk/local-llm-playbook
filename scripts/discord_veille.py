"""Validation du journal depuis Discord : un message par nouvelle, vous répondez par une réaction.

Le script envoie les brouillons, relit les réactions, publie ou écarte, puis s'arrête. À lancer toutes les quelques minutes (cron).
Seules les réactions de DISCORD_USER_ID comptent : un autre membre du salon ne peut rien publier.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import journal

API = "https://discord.com/api/v10"
YES, LEAD, NO = "✅", "⭐", "❌"
NAMES = ("DISCORD_BOT_TOKEN", "DISCORD_CHANNEL_ID", "DISCORD_USER_ID")
PER_RUN = 10  # au-delà, le reste part au passage suivant
STATES = {"published": (0x2DA3A5, "Publiée"), "dropped": (0x8A97AA, "Écartée"), "replaced": (0x8A97AA, "Remplacée par une version modifiée")}


class Refused(Exception):
    """Réponse de Discord qui demande une action de l'utilisateur."""


def ready() -> str | None:
    missing = [n for n in NAMES if not os.environ.get(n)]
    if missing:
        return f"Il manque {', '.join(missing)} : voir « Valider depuis Discord » dans .claude/skills/veille/notice.md."
    bad = [n for n in NAMES[1:] if not os.environ[n].isdigit()]
    return f"{', '.join(bad)} doit être un identifiant : une suite de chiffres." if bad else None


def call(method: str, path: str, body: dict | None = None):
    """Un appel à Discord. S'il demande d'attendre, on attend une minute au plus."""
    for _ in range(4):
        req = urllib.request.Request(f"{API}{path}", None if body is None else json.dumps(body).encode(), method=method, headers={
            "Authorization": f"Bot {os.environ['DISCORD_BOT_TOKEN']}", "Content-Type": "application/json", "User-Agent": "DiscordBot (https://discord.com, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                wait = float(json.loads(exc.read() or b"{}").get("retry_after", 5))
                if wait > 60:
                    raise Refused("Discord demande d'attendre plus d'une minute : le reste partira au prochain passage") from None
                time.sleep(wait + 0.1)
                continue
            if exc.code == 404 and "/messages/" in path:
                return "gone"
            why = {401: "jeton du bot refusé", 403: "le bot n'a pas les droits dans ce salon", 404: "salon introuvable"}.get(exc.code, f"erreur {exc.code}")
            raise Refused(why) from None
    raise Refused("Discord limite les envois : le reste partira au prochain passage")


def fingerprint(e: dict) -> str:
    return hashlib.sha256(json.dumps([e["title"], e["summary"], e["section"], e["url"]], ensure_ascii=False).encode()).hexdigest()[:16]


def message(e: dict, state: str | None = None) -> dict:
    color, label = STATES.get(state or "", (0x1D4FD7, f"{YES} publier   {LEAD} publier à la une   {NO} écarter"))
    fields = [{"name": e["title"]["en"][:256], "value": e["summary"]["en"][:1024]}]
    if not state and (alerts := journal.warnings(e)):
        fields.append({"name": "Attention", "value": "\n".join(alerts)[:1024]})
    return {"allowed_mentions": {"parse": []}, "embeds": [{
        "title": e["title"]["fr"][:256], "url": e["url"], "description": e["summary"]["fr"][:2000], "color": color, "fields": fields,
        "author": {"name": f"{journal.SECTIONS[e['section']]}, {e['date']}, {e['source']}"[:256]}, "footer": {"text": label}}]}


def decision(api, channel: str, mid: str, user: str) -> str | None:
    """La réaction de la bonne personne. Deux réactions contraires : on attend qu'elle en retire une."""
    path = f"/channels/{channel}/messages/{mid}"
    m = api("GET", path)
    if m == "gone":
        return "gone"
    # Le bot a posé une réaction de chaque : au-delà d'une, quelqu'un a répondu.
    counts = {r["emoji"]["name"]: r["count"] - bool(r.get("me")) for r in m.get("reactions", [])}
    found = set()
    for emoji in (YES, LEAD, NO):
        if counts.get(emoji, 0) < 1:
            continue
        # `after` rend la personne juste après cet identifiant : la réponse ne dépend pas du nombre de réactions.
        who = api("GET", f"{path}/reactions/{urllib.parse.quote(emoji)}?limit=1&after={int(user) - 1}")
        if isinstance(who, list) and any(u["id"] == user for u in who):
            found.add(emoji)
    if NO in found:
        return "no" if len(found) == 1 else None
    return "lead" if LEAD in found else "yes" if found else None


def sync(api=call, news_path: Path = journal.NEWS, queue_path: Path = journal.QUEUE) -> tuple[int, int, int]:
    """Relit les réponses, puis envoie les nouveaux brouillons. Renvoie (publiées, écartées, envoyées)."""
    channel, user = os.environ["DISCORD_CHANNEL_ID"], os.environ["DISCORD_USER_ID"]
    queue, news = journal.load(queue_path, {}), journal.load(news_path, [])
    published = dropped = sent = 0

    def close(e: dict, state: str) -> None:
        api("PATCH", f"/channels/{channel}/messages/{e['discord']}", message(e, state))
        for k in ("discord", "discord_print"):
            e.pop(k, None)
        journal.save(queue_path, queue)

    for e in [e for e in queue.values() if e.get("discord")]:
        if e["state"] != "draft":  # décidé entre-temps dans le terminal, ou arrêt juste avant la mise à jour du message
            close(e, e["state"])
            continue
        if e.get("discord_print") != fingerprint(e):  # texte modifié depuis l'envoi : l'ancien accord ne vaut plus
            close(e, "replaced")
            continue
        what = decision(api, channel, e["discord"], user)
        if what == "gone":  # message supprimé : on ne le renvoie pas, il reste dans `review`
            e.pop("discord")
            e["discord_off"] = True
        elif what in ("yes", "lead"):
            journal.publish(e, news, what == "lead", date.today().isoformat())
            e["state"] = "published"
            journal.save(news_path, news)
            published += 1
        elif what == "no":
            e["state"] = "dropped"
            dropped += 1
        else:
            continue
        journal.save(queue_path, queue)
        if what != "gone":
            close(e, e["state"])

    todo = [e for e in queue.values() if e["state"] == "draft" and e.get("title") and not e.get("discord") and not e.get("discord_off")]
    for e in sorted(todo, key=lambda e: (-e.get("score", 1), e["date"]))[:PER_RUN]:
        m = api("POST", f"/channels/{channel}/messages", message(e))
        e["discord"], e["discord_print"] = m["id"], fingerprint(e)
        journal.save(queue_path, queue)  # avant les réactions : un arrêt ici ne doit pas renvoyer le message
        sent += 1
        for emoji in (YES, LEAD, NO):
            api("PUT", f"/channels/{channel}/messages/{m['id']}/reactions/{urllib.parse.quote(emoji)}/@me")
            time.sleep(0.3 if api is call else 0)
    return published, dropped, sent
