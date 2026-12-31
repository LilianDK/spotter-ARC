"""Anmeldung und Rechte.

Prototyp: Der Admin meldet sich mit ADMIN_PASSWORD an und vergibt den Testnutzern ihre Passwörter. Anmeldungen stehen nur im
Arbeitsspeicher, nach einem Neustart melden sich alle neu an. Ohne gesetztes Passwort kommt niemand hinein.

Mit LOGIN=false entfällt die Anmeldung: Jeder, der die Adresse erreicht, handelt als Admin und kann alles lesen, ändern und löschen.
Ohne Angabe bleibt sie an, damit eine vergessene Einstellung die App nicht öffnet.
"""
import hashlib
import hmac
import os
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response

from models import LoginIn, StoredUser, User
from store import USERS

router = APIRouter(prefix="/api")
ADMIN = StoredUser(id="admin", name="Admin", right="admin")
COOKIE = "spotter_session"
SESSION_SECONDS = 12 * 3600
MAX_FAILURES, FAILURE_WINDOW = 10, 300   # je Name: höchstens 10 Fehlversuche in 5 Minuten


def login_enabled() -> bool:
    return os.getenv("LOGIN", "true").strip().lower() != "false"


# ---------- Passwörter ----------
_HASH_LOCK = threading.Lock()   # scrypt braucht 16 MB je Aufruf, daher immer nur einer


def _scrypt(password: str, salt: bytes) -> bytes:
    with _HASH_LOCK:
        return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


def _matches(password: str, stored: str) -> bool:
    salt, digest = stored.split(":")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)), bytes.fromhex(digest))


_NO_USER = hash_password(secrets.token_hex())   # damit unbekannte Namen genauso lange dauern


def _check_password(name: str, password: str) -> StoredUser | None:
    if name.casefold() == ADMIN.name.casefold():
        expected = os.getenv("ADMIN_PASSWORD", "")
        return ADMIN if expected and hmac.compare_digest(password.encode(), expected.encode()) else None
    user = next((u for u in USERS.load() if u.name.casefold() == name.casefold()), None)
    ok = _matches(password, user.password_hash if user and user.password_hash else _NO_USER)
    return user if ok and user and user.password_hash else None


# ---------- Anmeldungen ----------
@dataclass
class Session:
    user_id: str  # Kennung des angemeldeten Nutzers
    expires: float  # Ablauf der Anmeldung, gemessen mit time.monotonic()


_sessions: dict[str, Session] = {}
_failures: dict[str, list[float]] = {}
_LOCK = threading.Lock()


def end_sessions(user_id: str) -> None:
    """Nutzer überall abmelden, z. B. nach neuem Passwort oder Löschen."""
    with _LOCK:
        for token in [t for t, s in _sessions.items() if s.user_id == user_id]:
            del _sessions[token]


def _count_attempt(name: str) -> None:
    """Versuch vormerken, bei zu vielen ablehnen. Nach Erfolg wird der Zähler gelöscht."""
    now = time.monotonic()
    with _LOCK:
        for key in [k for k, times in _failures.items() if times[-1] < now - FAILURE_WINDOW]:
            del _failures[key]
        recent = [t for t in _failures.get(name, []) if t > now - FAILURE_WINDOW]
        if len(recent) >= MAX_FAILURES:
            raise HTTPException(429, "Zu viele Fehlversuche. Bitte in ein paar Minuten noch einmal versuchen.")
        _failures[name] = [*recent, now]


@router.post("/login")
def login(data: LoginIn, request: Request, response: Response) -> User:
    key = data.name.casefold()
    _count_attempt(key)
    user = _check_password(data.name, data.password)
    if not user:
        raise HTTPException(401, "Name oder Passwort stimmt nicht.")
    token, now = secrets.token_urlsafe(32), time.monotonic()
    with _LOCK:
        _failures.pop(key, None)
        for old in [t for t, s in _sessions.items() if s.expires < now]:
            del _sessions[old]
        _sessions[token] = Session(user.id, now + SESSION_SECONDS)
    https = "https" in (request.url.scheme, request.headers.get("x-forwarded-proto"))
    # Ohne Pfad gilt das Cookie nur für …/api, auch unter einem Unterpfad, und nicht für andere Apps auf demselben Host
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, path=None, httponly=True, samesite="lax", secure=https)
    return user.public()


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    with _LOCK:
        _sessions.pop(request.cookies.get(COOKIE, ""), None)
    response.set_cookie(COOKIE, "", max_age=0, path=None, httponly=True, samesite="lax")


# ---------- Rechte ----------
def logged_in(request: Request) -> StoredUser:
    """Wer wirklich angemeldet ist. Ohne Anmeldung ist das immer der Admin."""
    if not login_enabled():
        return ADMIN
    with _LOCK:
        session = _sessions.get(request.cookies.get(COOKIE, ""))
    if session and session.expires > time.monotonic():
        for user in [ADMIN, *USERS.load()]:
            if user.id == session.user_id:
                return user
    raise HTTPException(401, "Bitte anmelden.")


LoggedIn = Annotated[StoredUser, Depends(logged_in)]


def current_user(user: LoggedIn, x_test_user: Annotated[str | None, Header()] = None) -> StoredUser:
    """Mit wessen Rechten gehandelt wird. Nur der Admin kann über „Ansicht als“ einen anderen Nutzer ausprobieren."""
    if user.right != "admin" or x_test_user in (None, ADMIN.id):
        return user
    for other in USERS.load():
        if other.id == x_test_user:
            return other
    raise HTTPException(403, USERS.missing)


CurrentUser = Annotated[StoredUser, Depends(current_user)]


def require_admin(user: CurrentUser) -> None:
    if user.right != "admin":
        raise HTTPException(403, "Das darf nur der Admin.")


def require_editor(user: CurrentUser) -> None:
    if user.right not in ("admin", "anlegen"):
        raise HTTPException(403, "Dieser Nutzer darf nur sehen.")


def require_intake(request: Request, authorization: Annotated[str, Header()] = "", x_test_user: Annotated[str | None, Header()] = None) -> str:
    """Ausschreibungen anlegen: Nutzer mit Recht oder ein anderes System mit INTAKE_TOKEN. Antwort: wer es war."""
    expected = os.getenv("INTAKE_TOKEN", "")
    if authorization and login_enabled():
        if not expected or not hmac.compare_digest(authorization.encode(), f"Bearer {expected}".encode()):
            raise HTTPException(401, "Der Zugangsschlüssel stimmt nicht.")
        return "API"
    user = current_user(logged_in(request), x_test_user)
    require_editor(user)
    return user.name


LOGIN_REQUIRED = [Depends(logged_in)]
ADMIN_ONLY = [Depends(require_admin)]
EDITORS = [Depends(require_editor)]
IntakeName = Annotated[str, Depends(require_intake)]
