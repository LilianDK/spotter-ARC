"""Extractor-Microservice: nimmt eine Unterlage entgegen und liefert ihren Text zurück."""
import io
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePosixPath

import pdfplumber
from docx import Document
from docx.table import Table
from fastapi import FastAPI, File, HTTPException, UploadFile
from openpyxl import load_workbook
from pdfminer.pdftypes import resolve1
from pdfminer.utils import decode_text

app = FastAPI(title="spotter-ARC Extractor", version="0.1.0")
MAX_OFFICE_BYTES = 200 * 1024 * 1024  # entpackte Größe von Word-/Excel-Dateien
MAX_JSON_CHARS = 50 * 1024 * 1024     # Textlänge einer ausgelesenen JSON-Datei, lange Pfade können sie stark vergrößern
MAX_KEY = 120                         # längere JSON-Schlüssel werden gekürzt
LINES_PER_SECTION = 20                # Textdateien: so viele Zeilen je Fundstelle
HEADING_STYLES = ("heading", "berschrift", "überschrift", "title", "titel")   # Word-Formatvorlagen, auch deutsche


@dataclass
class Extracted:
    """Ausgelesener Text: Abschnitte als {"label": Fundstelle, "text"}. Kommentare und Seitenzahl gibt es nur bei PDF."""
    sections: list[dict]  # Abschnitte des Dokuments mit Fundstelle und Text
    comments: list[dict] = field(default_factory=list)  # Anmerkungen aus dem PDF mit Fundstelle und Text
    page_count: int | None = None  # Zahl der Seiten


@app.get("/health")
def health():
    return {"status": "ok"}


def _section(label: str, lines: list[str]) -> dict:
    return {"label": label, "text": "\n".join(lines)}


def _pdf_string(value) -> str:
    """Rohtext aus dem PDF dekodieren. pdfplumber hält einfache Texte (PDFDocEncoding) sonst für UTF-16."""
    value = resolve1(value)
    if isinstance(value, bytes):
        value = value[3:].decode("utf-8", "replace") if value.startswith(b"\xef\xbb\xbf") else decode_text(value)
    return str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _pdf_comments(page, number: int) -> list[dict]:
    """Anmerkungen einer PDF-Seite: Kommentartext und die markierte Stelle. Namen der Verfasser bleiben weg."""
    result = []
    try:
        annots, words = page.annots, page.extract_words()
    except Exception:  # fehlerhafte Anmerkungen dürfen das Auslesen des Textes nicht verhindern
        return result
    for a in annots:
        comment = _pdf_string((a.get("data") or {}).get("Contents"))
        if not comment or "Popup" in str((a.get("data") or {}).get("Subtype")):
            continue
        marked = " ".join(w["text"] for w in words if a["x0"] <= (w["x0"] + w["x1"]) / 2 <= a["x1"]
                          and a["top"] <= (w["top"] + w["bottom"]) / 2 <= a["bottom"])
        text = (f"Markierte Stelle: „{marked}“\n" if marked else "") + f"Kommentar: {comment}"
        result.append({"label": f"Seite {number}, Kommentar", "text": text})
    return result


def _pdf(data: bytes) -> Extracted:
    comments = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            comments += _pdf_comments(page, i)
        sections = [{"label": f"Seite {i}", "text": page.extract_text() or ""} for i, page in enumerate(pdf.pages, 1)]
    return Extracted(sections, comments, len(sections))


def _check_office(data: bytes) -> None:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        if sum(i.file_size for i in zf.infolist()) > MAX_OFFICE_BYTES:
            raise ValueError("Datei ist entpackt zu groß")


def _docx(data: bytes) -> Extracted:
    """Word kennt keine festen Seiten, Fundstelle ist deshalb die letzte Überschrift."""
    _check_office(data)
    sections, label, lines = [], "", []
    for block in Document(io.BytesIO(data)).iter_inner_content():  # Absätze und Tabellen in Lesereihenfolge
        if isinstance(block, Table):
            for row in block.rows:
                cells = [c.text.strip() for c in row.cells]
                lines.append(" | ".join(c for i, c in enumerate(cells) if i == 0 or c != cells[i - 1]))  # verbundene Zellen
            continue
        style = (block.style.style_id if block.style is not None else "") or ""
        if style.lower().startswith(HEADING_STYLES) and block.text.strip():
            sections.append(_section(label, lines))
            label, lines = f"Abschnitt „{block.text.strip()[:120]}“", []
        lines.append(block.text)
    sections.append(_section(label, lines))
    return Extracted([s for s in sections if s["text"].strip()])


def _xlsx(data: bytes) -> Extracted:
    _check_office(data)
    sections = []
    for sheet in load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets:
        lines = [" | ".join("" if v is None else str(v) for v in row)
                 for row in sheet.iter_rows(values_only=True) if any(v is not None for v in row)]
        sections.append(_section(f"Blatt „{sheet.title}“", lines))
    return Extracted(sections)


def _plain(data: bytes) -> Extracted:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # ältere Windows-Dateien
    lines = text.splitlines()
    return Extracted([_section(f"Zeilen {i + 1}–{min(i + LINES_PER_SECTION, len(lines))}", lines[i:i + LINES_PER_SECTION])
                      for i in range(0, len(lines), LINES_PER_SECTION)])


def _json_lines(value, path: str = ""):
    """Jeder Wert eine Zeile mit seinem ganzen Pfad, z. B. "Lose > 2 > Frist: 31.03.". So bleibt auch ein Ausschnitt verständlich.
    Leere Werte entfallen, Listen zählen ab 1."""
    if isinstance(value, (dict, list)):
        for key, item in value.items() if isinstance(value, dict) else enumerate(value, 1):
            yield from _json_lines(item, f"{path} > {str(key)[:MAX_KEY]}" if path else str(key)[:MAX_KEY])
    elif value not in (None, ""):
        text = {True: "ja", False: "nein"}[value] if isinstance(value, bool) else value
        yield f"{path}: {text}" if path else text


def _json(data: bytes) -> Extracted:
    """Fundstelle ist der oberste Schlüssel oder bei einer Liste die Nummer des Eintrags."""
    numbers_as_written = {"parse_int": str, "parse_float": str}   # 1200.50 soll nicht zu 1200.5 werden
    try:
        content = json.loads(data, **numbers_as_written)
    except UnicodeDecodeError:
        content = json.loads(data.decode("cp1252", errors="replace"), **numbers_as_written)
    if isinstance(content, dict):
        entries = [(f"Abschnitt „{key[:MAX_KEY]}“" if isinstance(value, (dict, list)) else "", {key: value}) for key, value in content.items()]
    elif isinstance(content, list):
        entries = [(f"Eintrag {i}", value) for i, value in enumerate(content, 1)]
    else:
        entries = [("", content)]
    sections, size = [], 0
    for label, value in entries:
        lines = []
        for line in _json_lines(value):
            size += len(line)
            if size > MAX_JSON_CHARS:
                raise ValueError("Datei ist ausgelesen zu groß")
            lines.append(line)
        if lines and sections and not label and not sections[-1]["label"]:   # einzelne Angaben nebeneinander bleiben zusammen
            sections[-1]["text"] += "\n" + "\n".join(lines)
        elif lines:
            sections.append(_section(label, lines))
    return Extracted(sections)


READERS = {".pdf": _pdf, ".docx": _docx, ".xlsx": _xlsx, ".txt": _plain, ".md": _plain, ".csv": _plain,
           ".json": _json}


@app.post("/extract")
def extract(file: UploadFile = File(...)):
    reader = READERS.get(PurePosixPath(file.filename or "").suffix.lower())
    if not reader:
        raise HTTPException(400, f"Dateityp nicht unterstützt. Möglich sind: {', '.join(READERS)}")
    try:
        result = reader(file.file.read())
    except Exception as exc:  # beschädigte oder verschlüsselte Dateien
        raise HTTPException(422, f"Datei konnte nicht gelesen werden ({exc.__class__.__name__}).")
    return {"filename": file.filename, "page_count": result.page_count, "sections": result.sections, "comments": result.comments,
            "char_count": sum(len(s["text"].strip()) for s in result.sections)}
