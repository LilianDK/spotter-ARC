"""Opportunity File: Arbeitsgrundlage für das Angebot, je Ausschreibung eine eigene Seite (static/opportunity.html)."""
from fastapi import APIRouter, HTTPException

from analysis.defaults import REPORT_SECTIONS
from analysis.models import Opportunity, Progress
from analysis.storage import opportunities as store
from auth import ADMIN_ONLY, EDITORS

router = APIRouter(prefix="/opportunities")
TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}


def _found(result):
    if not result:
        raise HTTPException(404, "Dieses Opportunity File gibt es nicht mehr.")
    return result


def _split(body: Opportunity) -> tuple[dict, dict]:
    data = body.model_dump(mode="json")
    return data, {key: data[key] for key in ("title", "client", "verdict", "deadline")}


@router.get("")
def get_list():
    return store.listing()


@router.post("", status_code=201, dependencies=EDITORS)
def create(body: Opportunity):
    return {"id": store.create(*_split(body))}


@router.get("/{opportunity_id}")
def get_one(opportunity_id: str):
    return {**_found(store.load(opportunity_id)), "titles": TITLES}


@router.put("/{opportunity_id}", dependencies=EDITORS)
def replace(opportunity_id: str, body: Opportunity):
    """Auswertung erneuern. Erledigt-Haken und Notizen bleiben erhalten."""
    _found(store.replace(opportunity_id, *_split(body)))
    return {"id": opportunity_id}


@router.put("/{opportunity_id}/progress", dependencies=EDITORS)
def put_progress(opportunity_id: str, body: Progress):
    _found(store.set_progress(opportunity_id, body.model_dump()))
    return body


@router.delete("/{opportunity_id}", dependencies=ADMIN_ONLY)
def delete(opportunity_id: str):
    _found(store.delete(opportunity_id))
    return get_list()
