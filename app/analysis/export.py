"""Ausgabedokumente: ein ZIP mit einem Ordner je Anatomie-Teil und darin Auswertung und Fragenkatalog als Word-Dateien mit Quellen."""
import io
import re
import zipfile
from collections.abc import Iterator

from analysis.models import ExportPart, ExportRequest, Finding, verdict_text
from analysis.report_html import render
from analysis.word import WordFile


def build_archive(req: ExportRequest) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, content in _files(req):
            zf.writestr(path, content)
    return out.getvalue()


def _files(req: ExportRequest) -> Iterator[tuple[str, bytes | str]]:
    """Alle Dateien des Archivs als (Pfad, Inhalt)."""
    if req.summary:
        yield "00 Überblick/Zusammenfassung.docx", _overview(req)
    yield "00 Überblick/Einstufung.docx", _classification(req)
    if req.report:
        yield "00 Überblick/Management-Bericht.html", render(req.report)
    for i, part in enumerate(req.parts, 1):
        name = safe_name(part.name)
        folder = f"{i:02d} {name}"
        yield f"{folder}/{name}.docx", _part(req, part)
        if part.findings is not None:
            yield f"{folder}/Kritische Prüfung {name}.docx", _review(req, part)
        if part.predictions is not None:
            yield f"{folder}/Legal-Vorhersage {name}.docx", _predictions(req, part)
        if part.passages and not part.error:
            yield f"{folder}/Fragenkatalog {name}.docx", _questions(req, part)
    if req.unassigned:
        yield f"{len(req.parts) + 1:02d} Nicht zugeordnet/Nicht zugeordnet.docx", _unassigned(req)


def safe_name(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", name).strip(" ._")[:80] or "Teil"


def _subtitle(req: ExportRequest, with_verdict: bool = False) -> str:
    return f"Ausschreibung: {req.name}" + (f" · Einstufung: {verdict_text(req.verdict)}" if with_verdict else "")


# ---------- Überblick ----------
def _classification(req: ExportRequest) -> bytes:
    word = WordFile(f"Einstufung: {verdict_text(req.verdict)}", _subtitle(req))
    word.heading("Begründung")
    word.text(req.reasoning)
    if req.evidence:
        word.heading("Belege")
    for e in req.evidence:
        word.quote(f"[{e.number}] {e.direction} · {e.place}", f"„{e.quote}“\n{e.reason}")
    word.heading("Ausgewertete Dokumente")
    word.bullets(req.documents)
    if req.warnings:
        word.heading("Nicht oder nur teilweise ausgewertet")
        word.bullets(req.warnings)
    word.hint()
    return word.to_bytes()


def _overview(req: ExportRequest) -> bytes:
    word = WordFile("Worum geht es?", _subtitle(req, with_verdict=True))
    word.points("Zusammenfassung", req.summary)
    word.passages("Quellen", req.summary_passages)
    word.hint()
    return word.to_bytes()


def _unassigned(req: ExportRequest) -> bytes:
    word = WordFile("Nicht zugeordnete Textstellen", _subtitle(req))
    word.passages("Textstellen", req.unassigned)
    return word.to_bytes()


# ---------- Je Anatomie-Teil ----------
def _part(req: ExportRequest, part: ExportPart) -> bytes:
    word = WordFile(part.name, _subtitle(req, with_verdict=True))
    if part.error:
        word.text(f"Dieser Teil konnte nicht ausgewertet werden: {part.error}")
    elif not part.passages:
        word.text("In den Unterlagen wurde zu diesem Teil nichts gefunden.")
    word.points("Zusammenfassung", part.summary)
    word.points("Deutung", part.interpretation)
    used = {n for p in [*part.summary, *part.interpretation] for n in p.sources}
    word.passages("Quellen", [x for x in part.passages if x.number in used])
    word.passages("Weitere zugeordnete Textstellen", [x for x in part.passages if x.number not in used])
    word.hint()
    return word.to_bytes()


def _review(req: ExportRequest, part: ExportPart) -> bytes:
    word = WordFile(f"Kritische Prüfung: {part.name}", _subtitle(req), landscape=True)
    if part.review_failed:
        word.text("Achtung: Die Prüfung ist unvollständig, ein Teil der Textstellen konnte nicht geprüft werden.")
    if part.findings:
        word.table((("Risiko", 1.7), ("Ziffer", 2.2), ("Thema", 2.8), ("Problem", 4.8), ("Wortlaut", 4.6),
                    ("Handlungsmöglichkeiten", 5.6), ("Fundstelle", 3.8)),
                   [(f.risk, f.clause or "–", f.topic, f.issue, f"„{f.quote}“", _measures(f), _places(part, f.sources)) for f in part.findings])
    else:
        word.text("Es wurden keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht.")
    word.text()
    word.text("Diese Prüfung ist eine Lesehilfe und keine Rechtsberatung.")
    word.hint()
    return word.to_bytes()


def _predictions(req: ExportRequest, part: ExportPart) -> bytes:
    word = WordFile(f"Voraussichtliche Einwände von Legal: {part.name}", _subtitle(req), landscape=True)
    if part.predict_failed:
        word.text("Achtung: Der Abgleich ist unvollständig, ein Teil der Textstellen konnte nicht verglichen werden.")
    if part.predictions:
        word.table((("Einspruch", 2.0), ("Ziffer", 2.2), ("Wortlaut", 5.0), ("Erwarteter Einwand", 4.2), ("Risiko", 3.8),
                    ("Handlungsmöglichkeiten", 5.4), ("Herkunft", 3.1)),
                   [(p.risk, p.clause or p.topic, f"„{p.quote}“\n{_places(part, p.sources)}", p.objection, p.issue, _measures(p),
                     _unique_lines(f"{x.organisation}: {x.place}" for x in p.precedents)) for p in part.predictions])
    else:
        word.text("Zu den früheren Kommentaren wurde keine vergleichbare Ziffer gefunden. Neue Probleme kann der Abgleich nicht erkennen.")
    word.text()
    word.text("Vorhersage aus früheren Kommentaren, keine Rechtsberatung und keine Stellungnahme der Rechtsabteilung.")
    word.hint()
    return word.to_bytes()


def _questions(req: ExportRequest, part: ExportPart) -> bytes:
    word = WordFile(f"Fragenkatalog: {part.name}", _subtitle(req), landscape=True)
    if part.questions:
        word.table((("Nr.", 1.2), ("Thema", 3.3), ("Was ist unklar?", 6.2), ("Bieterfrage", 7.6), ("Fundstelle", 4.6)),
                   [(str(i), q.topic, q.issue, q.question, _places(part, q.sources)) for i, q in enumerate(part.questions, 1)])
    else:
        word.text("Zu diesem Teil wurden keine offenen Fragen gefunden.")
    word.text()
    word.hint()
    return word.to_bytes()


def _unique_lines(lines) -> str:
    return "\n".join(dict.fromkeys(lines))


def _places(part: ExportPart, sources: list[int]) -> str:
    passages = {x.number: x for x in part.passages}
    return _unique_lines(passages[n].place for n in sources if n in passages) or "ohne Quelle"


def _measures(finding: Finding) -> str:
    return "\n".join(f"{m.kind.capitalize()}: {m.text}" if m.kind else m.text for m in finding.measures) or "–"
