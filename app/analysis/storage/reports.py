"""Früher abgelegte Management-Berichte. Neue entstehen aus der gespeicherten Auswertung."""
import re
from pathlib import Path

from analysis.storage.files import DATA

REPORT_DIR = DATA / "reports"


def find_report(report_id: str) -> Path | None:
    file = REPORT_DIR / f"{report_id}.html"
    return file if re.fullmatch(r"[0-9a-f]{32}", report_id) and file.exists() else None
