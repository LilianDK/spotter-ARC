"""Ausschreibungen und die Rückmeldungen der Abteilungen."""
from fastapi import APIRouter, HTTPException

import translations
from auth import ADMIN_ONLY, EDITORS, LOGIN_REQUIRED, CurrentUser, IntakeName
from fields import checked_values
from models import Tender, TenderIn, VoteIn
from store import DEPARTMENTS, LOCK, TENDERS, new_id
from translations import Language

router = APIRouter(prefix="/api")


@router.get("/tenders", dependencies=LOGIN_REQUIRED)
def list_tenders(lang: Language) -> list[Tender]:
    return translations.tenders(TENDERS.load(), lang)


@router.post("/tenders", status_code=201)
def create_tender(data: TenderIn, lang: Language, user: IntakeName) -> Tender:
    return translations.tender(add_tender(data, lang=lang, user=user), lang)


def add_tender(data: TenderIn, analysis_id: str | None = None, lang: str = "de", user: str = "") -> Tender:
    with LOCK:
        data.custom = checked_values(data.custom, {})
        tender = translations.accept_tender(Tender(id=new_id(), analysis_id=analysis_id, **data.model_dump()), None, lang, user)
        TENDERS.save([*TENDERS.load(), tender])
    translations.worker.wake()
    return tender


@router.get("/tenders/{tender_id}/translations", dependencies=LOGIN_REQUIRED)
def get_translations(tender_id: str) -> dict:
    """Herkunft der Übersetzungen: Quelle, Übersetzung, Richtung, Zeit, Modell, Version der Anweisung und Person."""
    tenders = TENDERS.load()
    return translations.of_tender(tenders[TENDERS.index(tenders, tender_id)])


@router.put("/tenders/{tender_id}", dependencies=EDITORS)
def update_tender(tender_id: str, data: TenderIn, lang: Language, user: CurrentUser) -> Tender:
    with LOCK:
        tenders = TENDERS.load()
        i = TENDERS.index(tenders, tender_id)
        old = tenders[i]
        data.custom = checked_values(data.custom, old.custom)
        new = Tender(id=old.id, example=old.example, votes=old.votes, analysis_id=old.analysis_id, **data.model_dump())
        tenders[i] = translations.accept_tender(new, old, lang, user.name)
        TENDERS.save(tenders)
    translations.worker.wake()
    return translations.tender(tenders[i], lang)


@router.delete("/tenders/{tender_id}", status_code=204, dependencies=ADMIN_ONLY)
def delete_tender(tender_id: str) -> None:
    with LOCK:
        tenders = TENDERS.load()
        del tenders[TENDERS.index(tenders, tender_id)]
        TENDERS.save(tenders)
    translations.worker.wake()   # löscht auch die Übersetzungen


@router.delete("/examples", status_code=204, dependencies=ADMIN_ONLY)
def delete_examples() -> None:
    with LOCK:
        TENDERS.save([t for t in TENDERS.load() if not t.example])


@router.put("/tenders/{tender_id}/votes/{department_id}")
def set_vote(tender_id: str, department_id: str, data: VoteIn, user: CurrentUser, lang: Language) -> Tender:
    """Rückmeldung einer Abteilung: anbieten, ablehnen oder null für wieder offen."""
    if user.right != "admin" and user.department != department_id:
        raise HTTPException(403, "Dieser Nutzer darf nur für die eigene Abteilung antworten.")
    with LOCK:
        DEPARTMENTS.index(DEPARTMENTS.load(), department_id)   # 404, falls es die Abteilung nicht gibt
        tenders = TENDERS.load()
        tender = tenders[TENDERS.index(tenders, tender_id)]
        if data.vote is None:
            tender.votes.pop(department_id, None)
        else:
            tender.votes[department_id] = data.vote
        TENDERS.save(tenders)
    return translations.tender(tender, lang)
