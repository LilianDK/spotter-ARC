"""Management-Bericht: Prompts, Analysen, Vorschau und abgelegte Berichte."""
from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import Field

from analysis import config
from analysis.api.common import dump, run_llm
from analysis.defaults import REPORT_SECTIONS
from analysis.llm import report
from analysis.models import AnalysisRequest, CondenseRequest, ReportRequest
from analysis.report_html import render
from analysis.storage import reports, settings
from auth import ADMIN_ONLY, EDITORS

router = APIRouter()
TITLES = {key: title for sections in REPORT_SECTIONS.values() for key, (title, _) in sections.items()}


@router.get("/report/prompts")
def get_prompts():
    """Bestandteile des Berichts mit ihrem aktuellen Prompt."""
    prompts = settings.load_report_prompts()
    return [{"key": key, "kind": kind, "title": TITLES[key], "prompt": prompts[key]}
            for kind, sections in REPORT_SECTIONS.items() for key in sections]


@router.put("/report/prompts", dependencies=ADMIN_ONLY)
def put_prompts(prompts: dict[str, Annotated[str, Field(max_length=5000)]]):
    """Schlüssel des Bestandteils -> Prompt. Leerer Text setzt diesen Prompt auf den Standard zurück."""
    settings.save_report_prompts(prompts)
    return get_prompts()


@router.post("/report/collect", dependencies=EDITORS)
async def collect(body: AnalysisRequest):
    """Angaben für die inhaltliche oder vertragliche Analyse aus einer Portion Absätze sammeln."""
    return await run_llm(report.collect(body.name, body.kind, dump(body.passages), settings.load_report_prompts()))


@router.post("/report/condense", dependencies=EDITORS)
async def condense(body: CondenseRequest):
    """Einen Bestandteil des Berichts mit seinem eigenen Prompt verdichten."""
    if body.key not in TITLES:
        raise HTTPException(404, "Diesen Bestandteil gibt es nicht.")
    return await run_llm(report.condense(body.name, TITLES[body.key], settings.load_report_prompts()[body.key],
                                         dump(body.items), dump(body.passages)))


@router.post("/report")
def preview(body: ReportRequest):
    """Bericht als HTML zurückgeben, ohne ihn abzulegen."""
    return HTMLResponse(render(body))


@router.post("/reports", status_code=201, dependencies=EDITORS)
def save(body: ReportRequest):
    """Bericht ablegen, damit die Ausschreibung darauf verlinken kann. Die Oberfläche ruft das erst nach OK auf."""
    path = f"berichte/{reports.save_report(render(body))}.html"
    return {"path": path, "url": f"{config.PUBLIC_URL}/api/analyse/{path}" if config.PUBLIC_URL else None}


@router.get("/berichte/{report_id}.html")
def get_report(report_id: str):
    file = reports.find_report(report_id)
    if file is None:
        raise HTTPException(404, "Diesen Bericht gibt es nicht.")
    return FileResponse(file, media_type="text/html", headers={
        "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'",
        "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"})
