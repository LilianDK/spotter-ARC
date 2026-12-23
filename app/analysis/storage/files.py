"""Dateien im Datenordner lesen und schreiben."""
import json
from pathlib import Path

from analysis import config

DATA = Path(config.DATA_DIR)


def read_text(path: Path) -> str:
    """Inhalt ohne Leerraum am Rand, leer, wenn es die Datei nicht gibt."""
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def read_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_text(path: Path, text: str) -> None:
    """Erst vollständig schreiben, dann ersetzen: Ein Abbruch lässt den alten Stand stehen."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, data) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2))
