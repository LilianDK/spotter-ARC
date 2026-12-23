"""Ausschreibungen und die Rückmeldungen der Abteilungen."""
from fastapi import APIRouter, HTTPException

from auth import ADMIN_ONLY, EDITORS, INTAKE, LOGIN_REQUIRED, CurrentUser
from fields import checked_values
from models import Tender, TenderIn, VoteIn
from store import DEPARTMENTS, LOCK, TENDERS, new_id

router = APIRouter(prefix="/api")


@router.get("/tenders", dependencies=LOGIN_REQUIRED)
def list_tenders() -> list[Tender]:
    return TENDERS.load()


@router.post("/tenders", status_code=201, dependencies=INTAKE)
def create_tender(data: TenderIn) -> Tender:
    return add_tender(data)


def add_tender(data: TenderIn, analysis_id: str | None = None) -> Tender:
    with LOCK:
        data.custom = checked_values(data.custom, {})
        tender = Tender(id=new_id(), analysis_id=analysis_id, **data.model_dump())
        TENDERS.save([*TENDERS.load(), tender])
        return tender


@router.put("/tenders/{tender_id}", dependencies=EDITORS)
def update_tender(tender_id: str, data: TenderIn) -> Tender:
    with LOCK:
        tenders = TENDERS.load()
        i = TENDERS.index(tenders, tender_id)
        old = tenders[i]
        data.custom = checked_values(data.custom, old.custom)
        tenders[i] = Tender(id=old.id, example=old.example, votes=old.votes, analysis_id=old.analysis_id, **data.model_dump())
        TENDERS.save(tenders)
        return tenders[i]


@router.delete("/tenders/{tender_id}", status_code=204, dependencies=ADMIN_ONLY)
def delete_tender(tender_id: str) -> None:
    with LOCK:
        tenders = TENDERS.load()
        del tenders[TENDERS.index(tenders, tender_id)]
        TENDERS.save(tenders)


@router.delete("/examples", status_code=204, dependencies=ADMIN_ONLY)
def delete_examples() -> None:
    with LOCK:
        TENDERS.save([t for t in TENDERS.load() if not t.example])


@router.put("/tenders/{tender_id}/votes/{department_id}")
def set_vote(tender_id: str, department_id: str, data: VoteIn, user: CurrentUser) -> Tender:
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
        return tender
