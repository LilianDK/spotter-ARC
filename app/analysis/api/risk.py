"""Risiko-Ampel: Regeln ansehen und ändern, Farben aller Ausschreibungen und die Verbindung von Ausschreibung und Auswertung."""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

import translations
from analysis import risk, running
from analysis.models import AnalysisLink, RunningStep
from analysis.risk import Rules, RulesIn
from analysis.storage import opportunities, settings
from auth import ADMIN_ONLY, EDITORS
from models import Tender
from store import LOCK, TENDERS
from translations import Language

router = APIRouter()


# ---------- Regeln ----------
@router.get("/risk/rules")
def get_rules():
    """Ansehen darf die Regeln jeder, damit sich jede Ampel nachvollziehen lässt."""
    return {"rules": settings.load_risk_rules(), "default": RulesIn()}


@router.put("/risk/rules", dependencies=ADMIN_ONLY)
def put_rules(body: RulesIn):
    old = settings.load_risk_rules()
    if body != RulesIn(**old.model_dump()):
        now = datetime.now(timezone.utc)
        same_review = (body.definitions, body.topics) == (old.definitions, old.topics)
        settings.save_risk_rules(Rules(**body.model_dump(), changed=now, review_changed=old.review_changed if same_review else now))
    return get_rules()


@router.post("/risk/preview", dependencies=ADMIN_ONLY)
def preview(body: RulesIn):
    """Welche Farbe jede ausgewertete Ausschreibung heute hat und mit den geänderten Regeln hätte."""
    old, new = settings.load_risk_rules(), Rules(**body.model_dump())
    sources = {x["id"]: x["risk"] for x in opportunities.listing()}
    return [{"title": t.title, "before": risk.light(sources[t.analysis_id], old)["level"], "after": risk.light(sources[t.analysis_id], new)["level"]}
            for t in TENDERS.load() if t.analysis_id in sources]


# ---------- Übersicht ----------
@router.get("/risk/lights")
def get_lights():
    """Ampel je gespeicherter Auswertung und laufende Auswertungen je Ausschreibung."""
    rules = settings.load_risk_rules()
    return {"rules_changed": rules.changed, "running": running.current(),
            "lights": {x["id"]: {**risk.light(x["risk"], rules), "verdict": x["verdict"], "saved_at": x["saved_at"]} for x in opportunities.listing()}}


@router.put("/tender/{tender_id}/running", status_code=204, dependencies=EDITORS)
def put_running(tender_id: str, body: RunningStep) -> None:
    TENDERS.index(TENDERS.load(), tender_id)   # 404, falls es die Ausschreibung nicht mehr gibt
    running.report(tender_id, body.step)


@router.put("/tender/{tender_id}/analysis", dependencies=EDITORS)
def link_analysis(tender_id: str, body: AnalysisLink, lang: Language) -> Tender:
    """Auswertung an eine vorhandene Ausschreibung hängen. Deren Angaben bleiben unverändert."""
    if not opportunities.exists(body.analysis_id):
        raise HTTPException(404, "Diese Auswertung gibt es nicht mehr.")
    with LOCK:
        tenders = TENDERS.load()
        tender = tenders[TENDERS.index(tenders, tender_id)]
        if any(t.analysis_id == body.analysis_id and t.id != tender_id for t in tenders):
            raise HTTPException(409, "Diese Auswertung gehört schon zu einer anderen Ausschreibung.")
        tender.analysis_id = body.analysis_id
        TENDERS.save(tenders)
    return translations.tender(tender, lang)
