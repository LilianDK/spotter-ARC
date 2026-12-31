"""Verarbeitung einer Ausschreibung. Die Oberfläche ruft die Schritte einzeln auf und zeigt so den Fortschritt."""
import base64
from datetime import datetime

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

import tenders
from analysis.api.common import MAX_BYTES, dump, extract_chunks, read_upload, run_llm
from analysis.archive import files_from_zip
from analysis.export import build_archive
from analysis.llm import anatomy, classification, findings, questions
from analysis.llm.overview import overview
from analysis.models import (AssignRequest, ClassifyRequest, ExportRequest, MergeRequest, OverviewRequest, PartRequest, QuestionMergeRequest,
                             QuestionRequest, SignalRequest, TenderEntry)
from analysis.storage import opportunities, settings
from auth import EDITORS, CurrentUser
from models import Tender, TenderIn
from store import TENDERS

router = APIRouter(dependencies=EDITORS)   # kostet Rechenzeit der KI oder legt etwas an


# ---------- Unterlagen ----------
@router.post("/unzip")
async def unzip(file: UploadFile = File(...)):
    """ZIP-Archiv öffnen und alle unterstützten Unterlagen zurückgeben."""
    try:
        files, skipped = files_from_zip(await read_upload(file), MAX_BYTES)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"files": [{"filename": name, "base64": base64.b64encode(data).decode()} for name, data in files],
            "skipped": skipped}


@router.post("/extract")
async def extract(file: UploadFile = File(...)):
    """Text einer Unterlage auslesen, aufgeteilt in Pakete für die KI."""
    return await extract_chunks(file)


# ---------- Einstufung ----------
@router.post("/signals")
async def signals(body: SignalRequest):
    """Textstellen für RFI oder RFP in einem Textpaket suchen. Nur wörtlich belegte Zitate kommen zurück."""
    found, rejected = await run_llm(classification.find_signals(body.document, dump(body.sections), settings.load_criteria()))
    return {"signals": found, "rejected": rejected}


@router.post("/classify")
async def classify(body: ClassifyRequest):
    """Ausschreibung anhand aller gefundenen Textstellen einstufen und begründen."""
    return await run_llm(classification.classify(body.name, dump(body.signals), settings.load_criteria()))


# ---------- RFx-Anatomie ----------
@router.post("/assign")
async def assign(body: AssignRequest):
    """Absätze eines Textpakets den Teilen der RFx-Anatomie zuordnen."""
    result = await run_llm(anatomy.assign(body.document, dump(body.sections), dump(body.parts)))
    return {"parts": [[body.parts[i].id for i in indices] for indices in result]}


@router.post("/part")
async def write_part(body: PartRequest):
    """Zusammenfassung und Deutung eines Anatomie-Teils mit dessen Prompt erstellen."""
    return await run_llm(anatomy.write_part(body.name, body.verdict, body.part.model_dump(), dump(body.passages)))


@router.post("/part/merge")
async def merge_part(body: MergeRequest):
    return await run_llm(anatomy.merge_part(body.name, body.verdict, body.part.model_dump(), dump(body.results)))


@router.post("/review")
async def review(body: PartRequest):
    """Ziffern eines Anatomie-Teils kritisch prüfen, z. B. Pönalen und Haftung in den Vertragsbedingungen."""
    found, rejected = await run_llm(findings.review(body.name, body.verdict, body.part.model_dump(), dump(body.passages),
                                                    settings.load_risk_rules()))
    return {"findings": found, "rejected": rejected}


@router.post("/questions")
async def ask_questions(body: QuestionRequest):
    """Unklare Themen eines Anatomie-Teils finden und Bieterfragen formulieren."""
    return await run_llm(questions.ask_questions(body.name, body.verdict, body.part.model_dump(), dump(body.passages), body.known))


@router.post("/questions/merge")
async def merge_questions(body: QuestionMergeRequest):
    return await run_llm(questions.merge_questions(body.name, body.part.model_dump(), dump(body.questions)))


# ---------- Ergebnis ----------
@router.post("/overview")
async def create_overview(body: OverviewRequest):
    """Gesamtzusammenfassung und Vorschlag für den Eintrag in der Übersicht. Legt nichts an."""
    return await run_llm(overview(body.name, body.verdict, dump(body.points), dump(body.passages)))


@router.post("/tender", status_code=201)
def add_tender(body: TenderEntry, user: CurrentUser) -> Tender:
    """Ausschreibung in die Übersicht aufnehmen. Die Oberfläche ruft das nur auf, wenn OK gedrückt wurde.

    Die vorgeschlagene Notiz schreibt die KI auf Deutsch, sie gilt deshalb unabhängig von der Oberfläche als deutscher Text."""
    if any(t.title.casefold() == body.title.casefold() and not t.example for t in TENDERS.load()):
        raise HTTPException(409, "In der Übersicht gibt es schon eine Ausschreibung mit diesem Titel. Bitte dort prüfen oder den Titel ändern.")
    if body.analysis_id and not opportunities.exists(body.analysis_id):
        raise HTTPException(404, "Diese Auswertung gibt es nicht mehr.")
    return tenders.add_tender(TenderIn(**body.model_dump(exclude={"analysis_id"})), body.analysis_id, user=user.name)


@router.post("/export")
def export(body: ExportRequest):
    """Ausgabedokumente als ZIP: je Anatomie-Teil ein Ordner mit Auswertung und Fragenkatalog."""
    return Response(build_archive(body), media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="rfx-anatomie_{datetime.now():%Y%m%d_%H%M%S}.zip"'})
