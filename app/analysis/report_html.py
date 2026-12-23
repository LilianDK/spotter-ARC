"""Aussehen des Management-Berichts: eine HTML-Datei ohne externe Bestandteile, zwei Seiten zum Umblättern.

Farben, Abstände und Druck stehen in templates/report.css, das Umblättern in templates/report.js."""
import base64
import re
from html import escape
from pathlib import Path

from analysis.defaults import REPORT_SECTIONS
from analysis.models import ReportItem, ReportRequest, verdict_text

ROOT = Path(__file__).parent
CSS = (ROOT / "templates/report.css").read_text(encoding="utf-8")
JS = (ROOT / "templates/report.js").read_text(encoding="utf-8")
# Icon steckt in der Datei, damit der Bericht auch ohne die App vollständig ist
ICON = base64.b64encode((ROOT.parent / "static/img/favicon.svg").read_bytes()).decode()

# Bestandteile je Seite: (Schlüssel, Breite und Farbe des Abschnitts, Art der Liste). "bars" zeigt Gewichtungen als Balken.
# "ungewoehnlich" fehlt hier, weil dieser Bestandteil als Tabelle erscheint (_clause_rows)
LAYOUT = {
    "content": (("aufgabe", "w3", ""), ("scope", "w3", ""), ("muss", "w3", ""), ("soll", "w3", ""),
                ("kriterien", "", "bars"), ("termine", "", "time"), ("deliverables", "", ""),
                ("kompetenzen", "w3", ""), ("nachweise", "w3", ""), ("risiken", "w3 alert", ""), ("offene_punkte", "w3 alert", "")),
    "contract": (("vertragsmodell", "", ""), ("haftung", "", ""), ("strafen", "alert", ""), ("ip", "", ""), ("zahlung", "", ""),
                 ("kuendigung", "", ""), ("compliance", "w6", "tiles")),
}


def _refs(sources: list[int]) -> str:
    return " ".join(f'<a class="ref" href="#q{n}">[{n}]</a>' for n in sources) or '<span class="check">ohne Quelle</span>'


def _item(i: ReportItem, extra: str = "") -> str:
    label = f"<b>{escape(i.label)}</b> " if i.label else ""
    check = ' <span class="check">Zahl prüfen</span>' if i.unverified else ""
    return f"<li>{label}{escape(i.text)} {_refs(i.sources)}{check}{extra}</li>"


def _bar(i: ReportItem) -> str:
    match = re.search(r"(\d{1,3})(?:[.,]\d+)?\s*(?:%|Prozent)", i.label)
    return f'<div class="bar"><i style="width:{min(int(match.group(1)), 100)}%"></i></div>' if match else ""


def _section(title: str, items: list[ReportItem], css: str, list_css: str) -> str:
    body = "".join(_item(i, _bar(i) if list_css == "bars" else "") for i in items)
    body = f'<ul class="{"" if list_css == "bars" else list_css}">{body}</ul>' if body else '<div class="none">In den Unterlagen nichts gefunden.</div>'
    return f'<section class="{css}"><h2>{escape(title)}</h2>{body}</section>'


def _sections(page: str, items: dict[str, list[ReportItem]]) -> str:
    """Bestandteile einer Seite in der Reihenfolge und Breite von LAYOUT, Titel aus defaults.py."""
    return "".join(_section(REPORT_SECTIONS[page][key][0], items.get(key, []), css, list_css) for key, css, list_css in LAYOUT[page])


def _head(req: ReportRequest, kind: str) -> str:
    facts = [("Einstufung", verdict_text(req.verdict)), ("Auftraggeber", req.client),
             ("Abgabefrist", f"{req.deadline:%d.%m.%Y}" if req.deadline else ""),
             ("Volumen", f"{req.volume_eur:,.0f} €".replace(",", ".") if req.volume_eur is not None else "")]
    listing = "".join(f"<span>{k}: <b>{escape(v)}</b></span>" for k, v in facts if v)
    return f'<div class="head"><div class="kind">{kind}</div><h1>{escape(req.title)}</h1><div class="facts">{listing}</div></div>'


def _foot(page: int) -> str:
    return (f'<div class="foot"><span>Von einem lokalen Sprachmodell erstellt, vor Entscheidungen anhand der Quellen prüfen.'
            f'{" Keine Rechtsberatung." if page == 2 else ""}</span><span>spotter-ARC · {page}/2</span></div>')


def _content(req: ReportRequest) -> str:
    if not any(req.content.values()):
        return '<section class="w6"><div class="none">Die inhaltliche Analyse konnte nicht erstellt werden.</div></section>'
    return _sections("content", req.content)


def _clause_rows(req: ReportRequest) -> str:
    """Ungewöhnliche Bedingungen. Risiko, Legal-Hinweis und Gegenmaßnahme kommen aus der Prüfung derselben Textstelle."""
    items = req.contract.get("ungewoehnlich", [])
    if not items:
        return '<div class="none">Nichts gefunden. Das ersetzt keine eigene Durchsicht.</div>'
    rows = ""
    for i in items:
        found = [x for x in req.clauses if set(x.sources) & set(i.sources)]   # höchstes Risiko steht vorn
        risk = f'<span class="risk {found[0].risk}">{found[0].risk}</span>' if found else "–"
        legal = '<span class="legal">Legal hat Vergleichbares schon beanstandet</span>' if any(x.legal for x in found) else ""
        measure = next((x.measure for x in found if x.measure), "")
        check = ' <span class="check">Zahl prüfen</span>' if i.unverified else ""
        rows += (f"<tr><td>{risk}</td><td><b>{escape(i.label) or '–'}</b></td><td>{escape(i.text)} {_refs(i.sources)}{check}{legal}</td>"
                 f"<td>{escape(measure) or '–'}</td></tr>")
    return ('<table><thead><tr><th style="width:84px">Risiko</th><th style="width:130px">Ziffer</th><th>Bedingung</th><th style="width:32%">Handlungsmöglichkeit</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>")


def _contract(req: ReportRequest) -> str:
    if not any(req.contract.values()):
        return '<section class="w6"><div class="none">Zu den Vertragsbedingungen liegt keine Analyse vor.</div></section>'
    clauses = f'<section class="w6 alert"><h2>{REPORT_SECTIONS["contract"]["ungewoehnlich"][0]}</h2>{_clause_rows(req)}</section>'
    return _sections("contract", req.contract) + clauses


def render(req: ReportRequest) -> str:
    groups = [*req.content.values(), *req.contract.values(), req.clauses]
    used = {n for items in groups for i in items for n in i.sources}
    sources = "".join(
        f'<div class="src" id="q{x.number}"><b>[{x.number}] {escape(x.place)}</b><br>'
        f'„{escape(" ".join(x.text.split()))}“</div>' for x in req.passages if x.number in used)
    return (
        '<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="robots" content="noindex"><title>{escape(req.title)}</title><link rel="icon" href="data:image/svg+xml;base64,{ICON}"><style>\n{CSS}</style></head><body>'
        '<main class="stage"><div class="sheet">'
        f'<article class="page">{_head(req, "Inhaltliche Analyse")}<div class="body">{_content(req)}</div>{_foot(1)}</article>'
        f'<article class="page back">{_head(req, "Vertragliche Analyse")}<div class="body">{_contract(req)}</div>{_foot(2)}</article>'
        '</div></main><div class="nav"><button type="button">‹ Inhalt</button><span id="num" aria-live="polite">Seite 1 von 2</span>'
        '<button type="button">Vertrag ›</button></div>'
        f'<details><summary>Quellen</summary>{sources or "Keine Quellen vorhanden."}</details><script>\n{JS}</script></body></html>')
