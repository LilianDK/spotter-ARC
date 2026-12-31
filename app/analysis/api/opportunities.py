"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

import translations
from analysis.api.common import REPORT_HEADERS
from analysis.defaults import REPORT_SECTIONS
from analysis.models import Opportunity, Progress
from analysis.report_html import render
from analysis.risk import risk_source
from analysis.storage import opportunities as store
from auth import ADMIN_ONLY, EDITORS, CurrentUser
from translations import Language

TOP = 3   # so viele Ziffern und Fragen zeigt die Übersicht
router = APIRouter(prefix="/opportunities")
TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}


def _found(result):
    if not result:
        raise HTTPException(404, "Dieses Opportunity File gibt es nicht mehr.")
    return result


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {**{key: data[key] for key in ("title", "client", "verdict", "deadline")}, "risk": risk_source(data)}


@router.get("")
def get_list():
    return store.listing()


@router.post("", status_code=201, dependencies=EDITORS)
def create(body: Opportunity):
    return {"id": store.create(*_split(body))}


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str, lang: Language):
    found = _found(store.load(opportunity_id))
    return {**found, "progress": translations.progress(opportunity_id, found["progress"], lang), "titles": TITLES}


@router.get("/{opportunity_id}/translations")
def get_translations(opportunity_id: str):
    """Herkunft der Übersetzungen in der Arbeitsliste."""
    return translations.of_file(opportunity_id, _found(store.load(opportunity_id))["progress"])


@router.get("/{opportunity_id}/brief")
def get_brief(opportunity_id: str):
    """Das Wichtigste für die Details in der Übersicht."""
    found = _found(store.load(opportunity_id))
    data = found["data"]
    answered = {x["text"] for x in found["progress"] if x["section"] == "fragen" and x["done"]}
    questions = [q["question"] for p in data["parts"] for q in p["questions"] or [] if q["question"] not in answered]
    return {"summary": [p["text"] for p in data["summary"]], "clauses": data["clauses"][:TOP], "clause_count": len(data["clauses"]),
            "questions": questions[:TOP], "question_count": len(questions)}


@router.get("/{opportunity_id}/report")
def get_report(opportunity_id: str):
    """Management-Bericht mit dem aktuellen Stand der Auswertung."""
    return HTMLResponse(render(Opportunity(**_found(store.load(opportunity_id))["data"])), headers=REPORT_HEADERS)


@router.put("/{opportunity_id}", dependencies=EDITORS)
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Erledigt-Haken und Notizen bleiben erhalten."""
    _found(store.replace(opportunity_id, *_split(body)))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress", dependencies=EDITORS)
def put_progress(opportunity_id: str, body: Progress, lang: Language, user: CurrentUser):
    entries = _found(store.load(opportunity_id))["progress"]
    entry = {**body.model_dump(), "note": translations.accept_note(opportunity_id, body.note, entries, lang, user.name)}
    _found(store.set_progress(opportunity_id, entry))
    translations.worker.wake()
    return body


@router.delete("/{opportunity_id}", dependencies=ADMIN_ONLY)
def delete(opportunity_id: str):
    _found(store.delete(opportunity_id))
    return get_list()
