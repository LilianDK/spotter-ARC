"""Frühere Legal-Kommentare: einlesen, je Organisation verwalten und mit neuen Verträgen abgleichen."""
from fastapi import APIRouter, File, HTTPException, UploadFile

from analysis import defaults
from analysis.api.common import dump, extract_chunks, run_llm
from analysis.llm import legal
from analysis.models import LegalDocument, PredictRequest, SignalRequest, TextSetting
from analysis.storage import legal as store
from analysis.storage import settings
from auth import ADMIN_ONLY, EDITORS

router = APIRouter(prefix="/legal")


@router.get("")
def get_legal():
    return {"prompt": settings.load_legal_prompt(), "default": defaults.LEGAL_PROMPT, "organisations": store.load_organisations()}


@router.put("/prompt", dependencies=ADMIN_ONLY)
def put_prompt(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_legal_prompt(body.text)
    return get_legal()


@router.post("/extract", dependencies=EDITORS)
async def extract(file: UploadFile = File(...)):
    """Text und PDF-Kommentare einer früheren Vertragsprüfung auslesen."""
    return await extract_chunks(file, with_comments=True)


@router.post("/points", dependencies=EDITORS)
async def find_points(body: SignalRequest):
    """Einwände aus einem Textpaket herauslesen. Speichert nichts."""
    points, rejected = await run_llm(legal.find_points(body.document, dump(body.sections)))
    return {"points": points, "rejected": rejected}


@router.post("/documents", dependencies=EDITORS)
def post_document(body: LegalDocument):
    store.add_document(body.organisation, body.name, [p.model_dump(exclude={"organisation", "document"}) for p in body.points])
    return get_legal()


@router.delete("/documents/{document_id}", dependencies=ADMIN_ONLY)
def delete_document(document_id: str):
    if not store.delete_document(document_id):
        raise HTTPException(404, "Dieses Dokument gibt es nicht mehr.")
    return get_legal()


@router.post("/predict", dependencies=EDITORS)
async def predict(body: PredictRequest):
    """Vorhersagen, bei welchen Ziffern Legal Einspruch erhebt, mit Wegen zur Risikobehandlung."""
    found, rejected = await run_llm(legal.predict(body.name, body.part.model_dump(), dump(body.passages), dump(body.points),
                                                  settings.load_legal_prompt()))
    return {"predictions": found, "rejected": rejected}
