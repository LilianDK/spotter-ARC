"""Gemeinsames für alle Schnittstellen: Uploads lesen und Fehler in HTTP-Antworten übersetzen."""
from collections.abc import Awaitable, Iterable

import httpx
from fastapi import HTTPException, UploadFile
from pydantic import BaseModel

from analysis import config
from analysis import extractor_client
from analysis import tracing
from analysis.llm.client import error_text
from analysis.passages import blocks, chunk

MAX_BYTES = config.MAX_UPLOAD_MB * 1024 * 1024
REPORT_HEADERS = {   # Berichte enthalten Texte der KI, sie dürfen nichts nachladen
    "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'",
    "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"}


def dump(items: Iterable[BaseModel]) -> list[dict]:
    return [x.model_dump() for x in items]


async def run_llm(call: Awaitable):
    """KI-Fehler: 502, wenn der Server selbst ausfällt (Abbruch), 422 bei unbrauchbarer Antwort (weitermachen)."""
    try:
        return await call
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise HTTPException(502, error_text(exc))
    except ValueError as exc:
        raise HTTPException(422, error_text(exc))


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"Datei größer als {config.MAX_UPLOAD_MB} MB.")
    return data


async def extract_chunks(file: UploadFile, with_comments: bool = False) -> dict:
    """Text einer Unterlage auslesen und in Pakete für die KI teilen."""
    data = await read_upload(file)
    with tracing.observe("extract-text", input={"filename": file.filename, "bytes": len(data)}) as span:
        try:
            extracted = await extractor_client.extract_text(file.filename or "Datei", data)
        except extractor_client.ExtractorError as exc:
            span.update(level="ERROR", status_message=str(exc))
            raise HTTPException(422, str(exc))
        span.update(output={"page_count": extracted["page_count"], "char_count": extracted["char_count"]})
    # PDF-Kommentare (Anmerkungen) zählen nur bei Legal-Kommentaren, sonst gälten sie als Text der Ausschreibung
    comments = extracted.get("comments", []) if with_comments else []
    if not extracted["char_count"] and not comments:
        raise HTTPException(422, "Kein Text gefunden (evtl. eingescanntes Dokument ohne Textebene).")
    return {"page_count": extracted["page_count"], "chunk_chars": config.LLM_CHUNK_CHARS,
            "chunks": chunk(blocks(extracted["sections"] + comments), config.LLM_CHUNK_CHARS)}
