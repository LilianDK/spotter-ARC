"""Datenmodelle der API (werden von FastAPI automatisch geprüft)."""
from datetime import date
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, field_validator

from analysis.passages import place

Name = Annotated[str, Field(max_length=1000)]      # Ausschreibung oder Dokument
Verdict = Annotated[str, Field(max_length=20)]     # RFI, RFP oder unklar
Prompt = Annotated[str, Field(max_length=20000)]
Risk = Literal["hoch", "mittel", "niedrig"]
Amount = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def verdict_text(verdict: str) -> str:
    """Einstufung in Worten, für Berichte und Word-Dateien."""
    return {"RFI": "eher RFI", "RFP": "eher RFP"}.get(verdict, "nicht eindeutig")


def not_blank(value: str, message: str) -> str:
    """Leerraum am Rand entfernen, leere Angaben ablehnen."""
    if not value.strip():
        raise ValueError(message)
    return value.strip()


class Located(BaseModel):
    """Etwas mit Dokument und Fundstelle."""
    @property
    def place(self) -> str:
        return place(self.document, self.location)


# ---------- Einstellungen ----------
class TextSetting(BaseModel):
    """Kriterien oder Prompt. Leer = Standard."""
    text: Prompt  # Text der Kriterien oder des Prompts


class Part(BaseModel):
    """Teil der RFx-Anatomie, wird zu einem Ordner mit eigenem Ausgabedokument."""
    id: str = Field(min_length=1, max_length=60)  # Kennung des Teils
    name: str = Field(min_length=1, max_length=100)  # Name des Teils, zugleich Name des Ordners
    description: str = Field(max_length=2000)            # was hineingehört, steuert die Zuordnung
    prompt: str = Field(min_length=1, max_length=20000)  # Auftrag für Zusammenfassung und Deutung
    question_prompt: Prompt = ""                         # worauf bei den Bieterfragen zu achten ist
    review_prompt: Prompt = ""                           # kritische Prüfung einzelner Ziffern, leer = keine

    @field_validator("name", "prompt")
    @classmethod
    def name_and_prompt_not_blank(cls, v: str) -> str:
        return not_blank(v, "Name und Prompt dürfen nicht leer sein.")


# ---------- Unterlagen und Einstufung ----------
class Section(BaseModel):
    label: str = ""   # Fundstelle, z. B. "Seite 3" oder "Abschnitt „Zuschlag“"
    text: str  # Text des Abschnitts


class SignalRequest(BaseModel):
    document: Name  # Name des Dokuments
    sections: list[Section] = Field(min_length=1)  # Abschnitte des Dokuments mit Fundstelle


class Signal(Located):
    document: str  # Name des Dokuments
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    direction: Literal["RFI", "RFP"]  # wofür die Stelle spricht
    strong: bool = False  # die Stelle spricht allein schon deutlich dafür
    reason: str  # warum die Stelle dafür spricht
    quote: str  # geprüftes wörtliches Zitat


class ClassifyRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    signals: list[Signal] = Field(max_length=5000)  # gefundene Textstellen aus allen Dokumenten


class Evidence(Signal):
    number: int  # Nummer des Belegs, auf die die Begründung verweist
    key: bool = False  # entscheidender Beleg, die KI nennt ihn in der Begründung


# ---------- RFx-Anatomie ----------
class Passage(Located):
    number: int  # Nummer des Absatzes, auf die Quellen verweisen
    document: str  # Name des Dokuments
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    text: str  # Text des Absatzes


class Point(BaseModel):
    text: str  # Aussage
    sources: list[int] = []  # Nummern der Absätze, die die Aussage belegen


class PartResult(BaseModel):
    summary: list[Point] = []  # Aussagen, die den Teil zusammenfassen
    interpretation: list[Point] = []  # Deutung: was daraus für den Bieter folgt


class Question(BaseModel):
    topic: str = ""  # Stichwort zur Frage
    issue: str = ""      # was unklar ist
    question: str        # ausformulierte Bieterfrage
    sources: list[int] = []  # Nummern der Absätze, um die es geht


class AssignRequest(BaseModel):
    document: Name  # Name des Dokuments
    sections: list[Section] = Field(min_length=1)  # Abschnitte, die zugeordnet werden
    parts: list[Part] = Field(min_length=1)  # Teile der RFx-Anatomie, die zur Wahl stehen


class PartRequest(BaseModel):
    """Aufgabe zu einem Anatomie-Teil und seinen Absätzen."""
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    part: Part  # Teil der RFx-Anatomie, um den es geht
    passages: list[Passage] = Field(min_length=1)  # Absätze, die dem Teil zugeordnet sind


class MergeRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    part: Part  # Teil der RFx-Anatomie, um den es geht
    results: list[PartResult] = Field(min_length=2)  # Teilergebnisse, die zusammengeführt werden


class QuestionRequest(PartRequest):
    known: list[str] = []   # Aussagen aus allen Teilen, damit nichts gefragt wird, was anderswo steht


class QuestionMergeRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    part: Part  # Teil der RFx-Anatomie, um den es geht
    questions: list[Question] = Field(min_length=1)  # Bieterfragen, die zusammengeführt werden


# ---------- Chat mit den Unterlagen ----------
class ChatPassage(Passage):
    parts: list[str] = []   # Teile der RFx-Anatomie, denen die KI den Absatz zugeordnet hat


class ChatIndexRequest(BaseModel):
    passages: list[Passage] = Field(min_length=1)  # Absätze der Unterlagen, die für die Suche vorbereitet werden


class ChatTurn(BaseModel):
    """Frühere Frage mit Antwort."""
    question: str = Field(max_length=2000)  # frühere Frage
    answer: str = Field("", max_length=20000)  # Antwort der KI darauf


class ChatPart(BaseModel):
    """Teil der RFx-Anatomie, dem die Frage zugeordnet werden kann."""
    id: str = Field(max_length=60)  # Kennung des Teils
    name: str = Field(max_length=100)  # Name des Teils
    description: str = Field("", max_length=2000)  # was in den Teil gehört, hilft der KI beim Zuordnen


class ChatRequest(BaseModel):
    """Frage zu den Unterlagen. passages: bei der Suche alle Absätze, bei der Antwort die gefundenen."""
    name: Name  # Name der Ausschreibung
    question: str = Field(max_length=2000)  # Frage an die Unterlagen
    history: list[ChatTurn] = Field([], max_length=20)  # frühere Fragen und Antworten für Rückfragen
    passages: list[ChatPassage] = Field(min_length=1)  # Absätze der Unterlagen
    parts: list[ChatPart] = []     # Teile, denen die Frage zugeordnet werden kann, leer = nicht zuordnen
    only: str = Field("", max_length=60)   # von Hand gewählt: nur in diesem Teil suchen

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Frage eingeben.")


# ---------- Kritische Prüfung und Legal-Kommentare ----------
class Measure(BaseModel):
    kind: str = ""   # vermeiden, vermindern, übertragen, akzeptieren
    text: str  # Beschreibung der Maßnahme


class Finding(BaseModel):
    """Ungünstige Ziffer aus der kritischen Prüfung."""
    clause: str = ""     # Ziffer, z. B. "§ 7 Abs. 2"; leer, wenn sie nicht im Text steht
    topic: str = ""  # Stichwort zum Inhalt der Ziffer
    risk: Risk  # Risiko für den Bieter
    topics: list[str] = []   # Themen aus den Regeln der Risiko-Ampel, die auf die Ziffer zutreffen
    issue: str  # was an der Ziffer ungünstig ist
    measures: list[Measure] = []  # Wege, mit dem Risiko umzugehen
    quote: str = ""      # geprüftes wörtliches Zitat
    sources: list[int] = []  # Nummern der Absätze, in denen das Zitat steht


class LegalPoint(Located):
    """Einwand aus einem früheren Legal-Kommentar."""
    topic: str = ""  # Stichwort, z. B. Vertragsstrafe
    objection: str = Field(min_length=1)  # was Legal beanstandet hat und warum
    position: str = ""        # was Legal stattdessen verlangt hat
    quote: str = ""  # geprüftes wörtliches Zitat aus dem Kommentar
    location: str = ""  # Fundstelle im Dokument, z. B. "Seite 3"
    organisation: str = ""    # für die Herkunftsangabe beim Abgleich
    document: str = ""  # Name des kommentierten Dokuments


class LegalDocument(BaseModel):
    organisation: str = Field(min_length=1, max_length=100)  # Organisation, zu der der Kommentar gehört
    name: str = Field(min_length=1, max_length=1000)  # Name des Dokuments
    points: list[LegalPoint] = Field(min_length=1, max_length=5000)  # Einwände, die im Dokument gefunden wurden

    @field_validator("organisation")
    @classmethod
    def organisation_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Organisation angeben.")


class Prediction(Finding):
    """Erwarteter Einspruch von Legal. risk ist hier die Wahrscheinlichkeit, issue das Risiko."""
    objection: str = ""  # was Legal voraussichtlich sagen wird
    precedents: list[LegalPoint] = []  # passende frühere Einwände, auf die sich die Vorhersage stützt


class PredictRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    part: Part  # Teil der RFx-Anatomie, der abgeglichen wird
    passages: list[Passage] = Field(min_length=1)  # Absätze des neuen Vertrags
    points: list[LegalPoint] = Field(min_length=1)  # frühere Einwände von Legal zum Vergleichen


# ---------- Überblick und Übersicht ----------
class OverviewRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    verdict: Verdict  # Einstufung: RFI, RFP oder unklar
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber


class TenderEntry(BaseModel):
    """Angaben für die Übersicht (TenderIn). Status und Phase gelten wie bei jedem neuen Eintrag (entdeckt, forming)."""
    title: str = Field(min_length=1, max_length=300)  # Titel der Ausschreibung
    client: str = Field("", max_length=200)  # Auftraggeber
    source: str = Field("", max_length=200)  # Quelle, aus der die Ausschreibung stammt
    url: str = Field("", max_length=2000)  # Link zur Ausschreibung
    deadline: date | None = None  # Abgabefrist
    volume_eur: Amount | None = None  # Auftragswert in Euro
    notes: str = Field("", max_length=10000)  # Notiz
    analysis_id: str | None = Field(None, max_length=60)   # gespeicherte Auswertung, die dazugehört

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte einen Titel eintragen.")

    @field_validator("url")
    @classmethod
    def only_web_links(cls, v: str) -> str:
        if v and not v.lower().startswith(("http://", "https://")):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return v


class AnalysisLink(BaseModel):
    """Auswertung, die zu einer Ausschreibung gehört."""
    analysis_id: str = Field(max_length=60)  # Kennung der gespeicherten Auswertung


class RunningStep(BaseModel):
    """Aktueller Schritt einer laufenden Auswertung, leer = fertig."""
    step: str = Field(max_length=300)  # Text zum aktuellen Schritt


# ---------- Management-Bericht ----------
class ReportItem(BaseModel):
    label: str = ""  # Stichwort vor dem Eintrag, z. B. Datum oder Gewichtung
    text: str  # Aussage des Eintrags
    sources: list[int] = []  # Nummern der Absätze, die den Eintrag belegen
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    kind: Literal["content", "contract"]  # Seite des Berichts: content = Inhalt, contract = Vertrag
    passages: list[Passage] = Field(min_length=1)  # Absätze, aus denen die Angaben gelesen werden


class CondenseRequest(BaseModel):
    name: Name  # Name der Ausschreibung
    key: str = Field(max_length=60)  # Bestandteil des Berichts, z. B. "termine", siehe defaults.py
    items: list[ReportItem] = Field(min_length=1)  # Einträge, die zusammengefasst werden
    passages: list[Passage] = []  # Absätze, auf die sich die Einträge stützen


class ReportClause(BaseModel):
    clause: str = ""  # Ziffer, z. B. "§ 7 Abs. 2"
    topic: str = ""  # Stichwort zum Inhalt der Ziffer
    risk: Risk  # Risiko hoch, mittel oder niedrig
    issue: str  # was an der Ziffer ungünstig ist
    quote: str = ""  # wörtliches Zitat aus dem Vertrag
    measure: str = ""  # Vorschlag, wie man mit dem Risiko umgeht
    reviewed_risk: Risk | None = None   # nur aus der kritischen Prüfung, zählt für die Risiko-Ampel. None = nur von Legal erwartet
    topics: list[str] = []              # zutreffende Themen der Risiko-Ampel
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []  # Nummern der Absätze, in denen die Ziffer steht


class ReportRequest(BaseModel):
    title: Name  # Titel der Ausschreibung
    client: str = ""  # Auftraggeber
    verdict: str = ""  # Einstufung: RFI, RFP oder unklar
    deadline: date | None = None  # Abgabefrist
    volume_eur: Amount | None = None  # Auftragswert in Euro
    content: dict[str, list[ReportItem]] = {}  # Angaben zum Inhalt je Bestandteil des Berichts
    contract: dict[str, list[ReportItem]] = {}  # Angaben zum Vertrag je Bestandteil des Berichts
    clauses: list[ReportClause] = []  # kritische Ziffern
    passages: list[Passage] = []  # Absätze, auf die der Bericht verweist


# ---------- Opportunity File ----------
class OpportunityPart(PartResult):
    id: str  # Kennung des Teils der RFx-Anatomie
    name: str  # Name des Teils
    description: str = ""  # was in den Teil gehört
    numbers: list[int] = []                   # Nummern der zugeordneten Absätze, danach filtert der Chat
    questions: list[Question] | None = None   # None = konnte nicht erstellt werden
    error: str | None = None  # Fehlermeldung, wenn der Teil nicht ausgewertet werden konnte


class Opportunity(ReportRequest):
    """Alles, was die eigene Seite einer Ausschreibung braucht. content und contract sind verdichtet, details enthält alle Angaben."""
    documents: list[str] = []  # Namen der ausgewerteten Dokumente
    summary: list[Point] = []  # Aussagen dazu, worum es in der Ausschreibung geht
    details: dict[str, list[ReportItem]] = {}  # alle Angaben je Bestandteil des Berichts, nicht verdichtet
    parts: list[OpportunityPart] = []  # Ergebnisse je Teil der RFx-Anatomie
    warnings: list[str] = []  # Hinweise, was nicht oder nur teilweise ausgewertet wurde
    review_gaps: list[str] | None = None   # was an der kritischen Prüfung fehlt, leer = vollständig, None = unbekannt (ältere Auswertung)
    reviewed_at: AwareDatetime | None = None   # Beginn der Prüfung, danach richtet sich, welche Regeln galten


class Progress(BaseModel):
    """Bearbeitungsstand zu einem Eintrag der Arbeitsliste oder zu einer Bieterfrage."""
    section: str = Field(max_length=60)  # Bereich der Arbeitsliste, in dem der Eintrag steht
    text: str = Field(min_length=1, max_length=5000)  # Wortlaut des Eintrags, daran hängt der Stand
    done: bool = False  # erledigt
    note: str = Field("", max_length=2000)  # Notiz des Teams


# ---------- Export ----------
class ExportPart(PartResult):
    name: str  # Name des Teils der RFx-Anatomie
    questions: list[Question] = []  # Bieterfragen zu diesem Teil
    findings: list[Finding] | None = None   # None = keine Prüfung vorgesehen oder nicht gelungen
    review_failed: bool = False  # die kritische Prüfung ist unvollständig
    predictions: list[Prediction] | None = None   # None = kein Abgleich mit früheren Kommentaren
    predict_failed: bool = False  # der Abgleich mit früheren Kommentaren ist unvollständig
    passages: list[Passage] = []  # Absätze, die dem Teil zugeordnet sind
    error: str | None = None  # Fehlermeldung, wenn der Teil nicht ausgewertet werden konnte


class ExportRequest(BaseModel):
    name: str  # Name der Ausschreibung
    documents: list[str]  # Namen der ausgewerteten Dokumente
    summary: list[Point] = []  # Aussagen dazu, worum es in der Ausschreibung geht
    summary_passages: list[Passage] = []  # Absätze, die die Zusammenfassung belegen
    verdict: str  # Einstufung: RFI, RFP oder unklar
    reasoning: str  # Begründung der Einstufung
    evidence: list[Evidence] = []  # Belege für die Einstufung
    parts: list[ExportPart] = []  # Ergebnisse je Teil der RFx-Anatomie
    unassigned: list[Passage] = []  # Absätze, die zu keinem Teil gehören
    warnings: list[str] = []  # Hinweise, was nicht oder nur teilweise ausgewertet wurde
    report: ReportRequest | None = None  # Angaben für den Management-Bericht, None = ohne Bericht
