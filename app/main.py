"""spotter-ARC · Übersicht der Ausschreibungen, die entdeckt und für ein Angebot evaluiert werden.

Aufbau:
  models.py       Datenmodelle der API
  store.py        Speichern als JSON-Dateien im Datenordner
  examples.py     Startwerte und erfundene Beispiele
  tenders.py      Ausschreibungen und Rückmeldungen der Abteilungen
  departments.py  Abteilungen
  fields.py       eigene Felder
  auth.py         Anmeldung und Rechte
  users.py        Testnutzer verwalten
  static/         Oberfläche (Aussehen: static/css/theme.css)
"""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import auth
import departments
import fields
import tenders
import users

BASE = Path(__file__).parent
VERSION = (BASE / "VERSION").read_text(encoding="utf-8").strip()
BUILD = os.getenv("APP_BUILD", "").strip()   # im Cluster der Image-Tag (sha-…)

app = FastAPI(title="spotter-ARC", version=VERSION)
app.include_router(auth.router)
app.include_router(tenders.router)   # jeder Aufruf dort nennt sein Recht selbst
for area in (departments, fields, users):
    app.include_router(area.router, dependencies=auth.LOGIN_REQUIRED)


@app.get("/healthz")
def healthz():
    """Lebenszeichen für Kubernetes."""
    return {"status": "ok"}


@app.get("/api/health")
def health():
    return {"app": "ok", "version": VERSION, "build": BUILD}


@app.middleware("http")
async def no_stale_static(request, call_next):
    """Browser soll Oberflächen-Dateien nach einem Update immer neu prüfen."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/", StaticFiles(directory=BASE / "static", html=True), name="static")
