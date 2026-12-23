"""Abgelegte Management-Berichte, damit spotter-ARC darauf verlinken kann."""
import re
from pathlib import Path
from uuid import uuid4

from analysis.storage.files import DATA, write_text

REPORT_DIR = DATA / "reports"


def save_report(html: str) -> str:
    """Bericht unter einer nicht erratbaren Kennung ablegen und die Kennung liefern."""
    report_id = uuid4().hex
    write_text(REPORT_DIR / f"{report_id}.html", html)
    return report_id


def find_report(report_id: str) -> Path | None:
    file = REPORT_DIR / f"{report_id}.html"
    return file if re.fullmatch(r"[0-9a-f]{32}", report_id) and file.exists() else None
