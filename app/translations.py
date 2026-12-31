"""Was Menschen eintragen, auf Deutsch und Englisch: Notizen und eigene Textfelder der Ausschreibungen, Notizen der Arbeitsliste.

Regeln und Prompt stehen in bilingual.py, die Ablage in bilingual_texts.py. Gespeichert bleibt immer der Wortlaut, den jemand geschrieben hat,
die Übersetzung ist für die Anzeige. Texte der KI, Kriterien, Anatomie, Regeln der Ampel und Prompts werden nicht übersetzt.
"""
import logging
from typing import Annotated

import httpx
from fastapi import Depends, Header

import bilingual
import bilingual_texts
import store
from analysis import config
from analysis.llm.client import HEADERS
from analysis.storage import opportunities
from analysis.storage.files import read_json
from models import Tender

NOTES = ("*.note",)
TIMEOUT = 300   # Sekunden je Text
# Sprache der eingetragenen Texte in Anfrage und Antwort: de oder en, ohne Angabe Deutsch
Language = Annotated[str, Depends(lambda x_language=Header(None): bilingual.language(x_language))]
_log = logging.getLogger("translation")


def _patterns() -> list[str]:
    """Textfelder einer Ausschreibung. Titel, Auftraggeber und Quelle sind Namen und in beiden Sprachen gleich."""
    return ["notes", *(f"custom.{f.id}" for f in store.FIELDS.load() if f.type == "text")]


def _documents():
    patterns = _patterns()
    for tender in store.TENDERS.load():
        yield f"tender/{tender.id}", tender.model_dump(), patterns
    for file in opportunities.OPPORTUNITY_DIR.glob("*/summary.json"):
        yield f"file/{file.parent.name}", read_json(file.parent / "progress.json", []), NOTES


texts = bilingual_texts.Texts(lambda: store.DATA_DIR / "translations.db", _documents)


def _ask(prompt: str) -> str | None:
    payload = {"model": config.LLM_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "stream": False}
    try:
        r = httpx.post(f"{config.LLM_BASE_URL}/chat/completions", json=payload, headers=HEADERS, verify=config.LLM_VERIFY_SSL,
                       timeout=httpx.Timeout(TIMEOUT, connect=10))
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"] or ""
    except Exception as exc:   # noqa: BLE001  egal warum: Die Übersetzung bleibt ausstehend und wird später nachgeholt
        _log.warning("model not usable for translations: %s", type(exc).__name__)
        return None


worker = bilingual.Worker(texts, _ask, lambda: config.LLM_MODEL)


# ---------- Ausschreibungen ----------
def tender(item: Tender, lang: str) -> Tender:
    return Tender(**texts.shown(f"tender/{item.id}", item.model_dump(), _patterns(), lang))


def tenders(items: list[Tender], lang: str) -> list[Tender]:
    return [tender(item, lang) for item in items]


def accept_tender(new: Tender, old: Tender | None, lang: str, user: str) -> Tender:
    """Die Ausschreibung so, wie sie gespeichert wird. Danach worker.wake()."""
    return Tender(**texts.accept(f"tender/{new.id}", new.model_dump(), old and old.model_dump(), _patterns(), lang, user))


def of_tender(item: Tender) -> dict:
    place = f"tender/{item.id}"
    return {"waiting": texts.waiting(place, item.model_dump(), _patterns()), "log": texts.log(place)}


# ---------- Arbeitsliste ----------
def progress(opportunity_id: str, entries: list[dict], lang: str) -> list[dict]:
    return texts.shown(f"file/{opportunity_id}", entries, NOTES, lang)


def accept_note(opportunity_id: str, note: str, entries: list[dict], lang: str, user: str) -> str:
    return texts.accept(f"file/{opportunity_id}", [{"note": note}], entries, NOTES, lang, user)[0]["note"]


def of_file(opportunity_id: str, entries: list[dict]) -> dict:
    place = f"file/{opportunity_id}"
    return {"waiting": texts.waiting(place, entries, NOTES), "log": texts.log(place)}
