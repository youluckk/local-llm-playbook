"""Contrôle d'accès au dashboard : jeton secret, en-tête Host et en-tête Origin."""

from __future__ import annotations

import hmac
import ipaddress
import os
import secrets
import socket
import urllib.parse
from http.cookies import CookieError, SimpleCookie
from typing import Mapping

TOKEN_ENV = "PLAYBOOK_TOKEN"
HOSTS_ENV = "PLAYBOOK_ALLOWED_HOSTS"
MIN_TOKEN_LEN = 16


def session_token() -> str:
    """Jeton choisi par l'utilisateur (PLAYBOOK_TOKEN), sinon un nouveau à chaque lancement."""
    chosen = os.environ.get(TOKEN_ENV, "").strip()
    if not chosen:
        return secrets.token_urlsafe(24)
    if len(chosen) < MIN_TOKEN_LEN or not all(c.isascii() and (c.isalnum() or c in "-_") for c in chosen):
        raise ValueError(f"{TOKEN_ENV}: use at least {MIN_TOKEN_LEN} letters, digits, '-' or '_'.")
    return chosen


def _host_name(netloc: str) -> str:
    try:
        return (urllib.parse.urlsplit(f"//{netloc}").hostname or "").rstrip(".").lower()
    except ValueError:
        return ""


def host_allowed(host_header: str | None) -> bool:
    """Accepte les adresses IP et les noms de cette machine.

    Un site piégé peut faire pointer son propre nom de domaine vers ce PC (DNS rebinding),
    mais il garde alors ce nom dans l'en-tête Host.
    """
    name = _host_name(host_header or "")
    if not name:
        return False
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        pass
    me = socket.gethostname().split(".")[0].lower()
    extra = {h.strip().lower() for h in os.environ.get(HOSTS_ENV, "").split(",") if h.strip()}
    return (
        name in {"localhost", me, f"{me}.local", socket.gethostname().lower()} | extra
        or (name.startswith(f"{me}.") and name.endswith(".ts.net"))
    )


def origin_allowed(headers: Mapping[str, str]) -> bool:
    """Refuse les requêtes envoyées par une page qui n'est pas le dashboard lui-même."""
    origin = headers.get("Origin")
    if origin is not None:
        return urllib.parse.urlsplit(origin).netloc.lower() == (headers.get("Host") or "").lower() != ""
    return headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none")


def same_token(given: str | None, expected: str) -> bool:
    return bool(given) and hmac.compare_digest(given.encode("utf-8", "replace"), expected.encode("utf-8"))


def cookie_name(port: int) -> str:
    # Un cookie est partagé entre les ports d'une même machine : le port évite les collisions.
    return f"playbook_{port}"


def has_token(headers: Mapping[str, str], port: int, expected: str) -> bool:
    scheme, _, value = (headers.get("Authorization") or "").partition(" ")
    if scheme.lower() == "bearer" and same_token(value.strip(), expected):
        return True
    try:
        morsel = SimpleCookie(headers.get("Cookie") or "").get(cookie_name(port))
    except CookieError:
        return False
    return same_token(morsel.value if morsel else None, expected)
