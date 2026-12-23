"""Opportunity Files: je Ausschreibung ein Ordner mit der Auswertung und den Bearbeitungsständen des Angebotsteams."""
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from analysis.risk import risk_source
from analysis.storage.files import DATA, read_json, write_json

OPPORTUNITY_DIR = DATA / "opportunities"
_lock = Lock()   # Bearbeitungsstände werden gelesen, geändert und zurückgeschrieben


def _folder(opportunity_id: str) -> Path | None:
    folder = OPPORTUNITY_DIR / opportunity_id
    return folder if re.fullmatch(r"[0-9a-f]{32}", opportunity_id) and folder.is_dir() else None


def exists(opportunity_id: str) -> bool:
    return _folder(opportunity_id) is not None


def create(data: dict, summary: dict) -> str:
    opportunity_id = uuid4().hex
    _write(OPPORTUNITY_DIR / opportunity_id, data, summary)
    return opportunity_id


def replace(opportunity_id: str, data: dict, summary: dict) -> bool:
    """Auswertung erneuern, die Bearbeitungsstände bleiben. False, wenn es das Opportunity File nicht gibt."""
    folder = _folder(opportunity_id)
    if folder:
        _write(folder, data, summary)
    return folder is not None


def _write(folder: Path, data: dict, summary: dict) -> None:
    write_json(folder / "data.json", data)
    # Kurzfassung für die Liste, damit sie nicht alle Unterlagen lesen muss. Zuletzt geschrieben: Erst dann ist die Datei vollständig
    write_json(folder / "summary.json", {**summary, "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})


def load(opportunity_id: str) -> dict | None:
    folder = _folder(opportunity_id)
    if folder is None or not (folder / "summary.json").exists():
        return None
    return {"id": opportunity_id, "saved_at": read_json(folder / "summary.json", {})["saved_at"],
            "data": read_json(folder / "data.json", {}), "progress": read_json(folder / "progress.json", [])}


def listing() -> list[dict]:
    """Kurzfassungen, zuletzt gespeicherte zuerst."""
    files = OPPORTUNITY_DIR.glob("*/summary.json")
    return sorted((_short(f) for f in files), key=lambda x: x["saved_at"], reverse=True)


def _short(file: Path) -> dict:
    summary = {"id": file.parent.name, **read_json(file, {})}
    # Vor Version 0.8.0 fehlen die Angaben für die Risiko-Ampel in der Kurzfassung
    return summary if "risk" in summary else {**summary, "risk": risk_source(read_json(file.parent / "data.json", {}))}


def set_progress(opportunity_id: str, entry: dict) -> bool:
    """Stand zu einem Eintrag speichern. Er hängt an Bereich und Text, weil eine neue Auswertung andere Einträge liefern kann."""
    with _lock:
        folder = _folder(opportunity_id)
        if folder is None:
            return False
        others = [x for x in read_json(folder / "progress.json", []) if (x["section"], x["text"]) != (entry["section"], entry["text"])]
        write_json(folder / "progress.json", others + ([entry] if entry["done"] or entry["note"] else []))
        return True


def delete(opportunity_id: str) -> bool:
    with _lock:
        folder = _folder(opportunity_id)
        if folder:
            shutil.rmtree(folder)
        return folder is not None
