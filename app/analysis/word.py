"""Word-Dateien mit einheitlichem Aussehen: Überschrift, Aussagen mit Quellen, Textstellen und Tabellen."""
import io
import re
from collections.abc import Iterable

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm, Pt, RGBColor

from analysis.models import Passage, Point

NAVY, BLUE, MUTED = RGBColor(0x0B, 0x1F, 0x3D), RGBColor(0x1F, 0x5F, 0xBF), RGBColor(0x5B, 0x6B, 0x82)


def clean(text: str) -> str:
    """Steuerzeichen entfernen, die Word-Dateien beschädigen."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]", "", text)


class WordFile:
    def __init__(self, title: str, subtitle: str, landscape: bool = False):
        self.doc = Document()
        self._set_styles()
        self.doc.add_paragraph(clean(title), style="Title")
        self.doc.add_paragraph().add_run(clean(subtitle)).font.color.rgb = MUTED
        if landscape:
            section = self.doc.sections[0]
            section.orientation = WD_ORIENT.LANDSCAPE
            section.page_width, section.page_height = Cm(29.7), Cm(21)
            section.left_margin = section.right_margin = Cm(2)

    def _set_styles(self) -> None:
        normal = self.doc.styles["Normal"].font
        normal.name, normal.size = "Segoe UI", Pt(10.5)
        for name, size in (("Title", 22), ("Heading 1", 14)):
            style = self.doc.styles[name]
            style.font.name, style.font.size, style.font.color.rgb = "Segoe UI", Pt(size), NAVY
            fonts = style.element.rPr.rFonts  # Design-Schriften der Vorlage hätten sonst Vorrang
            for key in list(fonts.attrib):
                if key.endswith("Theme"):
                    del fonts.attrib[key]

    def heading(self, text: str) -> None:
        self.doc.add_heading(text, 1)

    def text(self, text: str = "") -> None:
        self.doc.add_paragraph(clean(text))

    def bullets(self, items: Iterable[str]) -> None:
        for item in items:
            self.doc.add_paragraph(clean(item), style="List Bullet")

    def quote(self, source: str, text: str) -> None:
        """Absatz mit blauer Quellenangabe, darunter der Text."""
        par = self.doc.add_paragraph()
        head = par.add_run(clean(source))
        head.bold, head.font.color.rgb = True, BLUE
        par.add_run(clean(f"\n{text}"))

    def points(self, heading: str, points: list[Point]) -> None:
        if not points:
            return
        self.heading(heading)
        for p in points:
            par = self.doc.add_paragraph(clean(p.text) + " ", style="List Bullet")
            par.add_run("".join(f"[{n}]" for n in p.sources) or "(ohne Quelle)").font.color.rgb = BLUE

    def passages(self, heading: str, passages: list[Passage]) -> None:
        if not passages:
            return
        self.heading(heading)
        for x in passages:
            self.quote(f"[{x.number}] {x.place}", f"„{' '.join(x.text.split())}“")

    def table(self, columns: tuple[tuple[str, float], ...], rows: list[tuple[str, ...]]) -> None:
        """columns: (Titel, Breite in cm)"""
        table = self.doc.add_table(rows=1, cols=len(columns), style="Light Grid Accent 1")
        table.autofit = False
        for cell, (title, _) in zip(table.rows[0].cells, columns):
            cell.text = title
        for row in rows:
            for cell, value in zip(table.add_row().cells, row):
                cell.text = clean(value)
        for column, (_, width) in zip(table.columns, columns):
            column.width = Cm(width)   # Word liest die Zellbreite, LibreOffice die Spaltenbreite
        for row in table.rows:
            for cell, (_, width) in zip(row.cells, columns):
                cell.width = Cm(width)
                for run in cell.paragraphs[0].runs:
                    run.font.size = Pt(9)

    def hint(self) -> None:
        run = self.doc.add_paragraph().add_run("Von einem lokalen Sprachmodell erstellt. Bitte vor der Verwendung anhand der Quellen prüfen.")
        run.italic, run.font.color.rgb = True, MUTED

    def to_bytes(self) -> bytes:
        out = io.BytesIO()
        self.doc.save(out)
        return out.getvalue()
