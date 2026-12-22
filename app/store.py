"""JSON-Dateien im Datenordner, eine je Sammlung (genau ein Prozess schreibt).

Wer liest und danach schreibt, hält dabei LOCK, damit sich gleichzeitige Änderungen nicht überschreiben.
"""
import json
import os
import threading
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel

import examples
from models import CustomField, Department, StoredUser, Tender

DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
LOCK = threading.Lock()


def new_id() -> str:
    return uuid4().hex


class Collection[T: BaseModel]:
    """Liste von Einträgen mit `id`. Fehlt die Datei noch, gelten die Startwerte."""

    def __init__(self, filename: str, model: type[T], defaults: Callable[[], list[T]], missing: str):
        self.filename = filename
        self.model = model
        self.defaults = defaults
        self.missing = missing   # Fehlertext, wenn ein Eintrag nicht (mehr) da ist

    def load(self) -> list[T]:
        path = DATA_DIR / self.filename
        if not path.exists():
            return self.defaults()
        return [self.model(**item) for item in json.loads(path.read_text(encoding="utf-8"))]

    def save(self, items: list[T]) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path = DATA_DIR / self.filename
        tmp = path.with_suffix(".tmp")   # erst vollständig schreiben, dann ersetzen
        tmp.write_text(json.dumps([i.model_dump(mode="json") for i in items], ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)

    def index(self, items: list[T], item_id: str) -> int:
        for i, item in enumerate(items):
            if item.id == item_id:
                return i
        raise HTTPException(404, self.missing)


def require_unique_name(name: str, others: list) -> None:
    if name.casefold() in {o.name.casefold() for o in others}:
        raise HTTPException(400, f"„{name}“ gibt es schon.")


TENDERS = Collection("tenders.json", Tender, examples.tenders, "Diese Ausschreibung gibt es nicht mehr.")
DEPARTMENTS = Collection("departments.json", Department, examples.departments, "Diese Abteilung gibt es nicht.")
FIELDS = Collection("fields.json", CustomField, list, "Dieses Feld gibt es nicht mehr.")
USERS = Collection("users.json", StoredUser, examples.users, "Diesen Testnutzer gibt es nicht mehr.")
