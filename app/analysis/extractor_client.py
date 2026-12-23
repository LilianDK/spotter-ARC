"""Aufrufe an den Extractor-Microservice (Text aus Unterlagen auslesen)."""
import httpx

from analysis import config

TIMEOUT = 120


class ExtractorError(Exception):
    pass


async def check() -> str:
    async with httpx.AsyncClient(timeout=5) as client:
        try:
            r = await client.get(f"{config.EXTRACTOR_URL}/health")
        except httpx.HTTPError as exc:
            return f"nicht erreichbar ({exc.__class__.__name__})"
    return "ok" if r.status_code == 200 else f"Fehler {r.status_code}"


async def extract_text(filename: str, data: bytes) -> dict:
    """Liefert {"sections": [{"label", "text"}], "page_count", "char_count"}."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r = await client.post(f"{config.EXTRACTOR_URL}/extract", files={"file": (filename, data)})
    except httpx.HTTPError as exc:
        raise ExtractorError(f"Extractor nicht erreichbar: {exc.__class__.__name__}")
    if r.status_code != 200:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text[:300]
        raise ExtractorError(f"Auslesen fehlgeschlagen: {detail}")
    return r.json()
