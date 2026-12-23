"""Einwände aus früheren Legal-Kommentaren je Organisation (data/legal.json). Die hochgeladenen Dateien werden nicht gespeichert."""
import threading
from uuid import uuid4

from analysis.storage.files import DATA, read_json, write_json

LEGAL_FILE = DATA / "legal.json"
_lock = threading.Lock()   # Lesen, Ändern und Schreiben gehören zusammen


def load_organisations() -> list[dict]:
    """Liefert [{"id", "name", "documents": [{"id", "name", "points"}]}]."""
    with _lock:
        return read_json(LEGAL_FILE, [])


def add_document(organisation: str, name: str, points: list[dict]) -> None:
    """Ein Dokument mit gleichem Namen in derselben Organisation wird ersetzt."""
    with _lock:
        organisations = read_json(LEGAL_FILE, [])
        org = next((o for o in organisations if o["name"].casefold() == organisation.casefold()), None)
        if org is None:
            org = {"id": uuid4().hex, "name": organisation, "documents": []}
            organisations.append(org)
        others = [d for d in org["documents"] if d["name"] != name]
        org["documents"] = [*others, {"id": uuid4().hex, "name": name, "points": points}]
        write_json(LEGAL_FILE, organisations)


def delete_document(document_id: str) -> bool:
    """False, wenn es das Dokument nicht gibt. Organisationen ohne Dokumente verschwinden."""
    with _lock:
        organisations = read_json(LEGAL_FILE, [])
        if not any(d["id"] == document_id for o in organisations for d in o["documents"]):
            return False
        for org in organisations:
            org["documents"] = [d for d in org["documents"] if d["id"] != document_id]
        write_json(LEGAL_FILE, [o for o in organisations if o["documents"]])
        return True
