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
    text: Prompt


class Part(BaseModel):
    """Teil der RFx-Anatomie, wird zu einem Ordner mit eigenem Ausgabedokument."""
    id: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=100)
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
    text: str


class SignalRequest(BaseModel):
    document: Name
    sections: list[Section] = Field(min_length=1)


class Signal(Located):
    document: str
    location: str = ""
    direction: Literal["RFI", "RFP"]
    strong: bool = False
    reason: str
    quote: str


class ClassifyRequest(BaseModel):
    name: Name
    signals: list[Signal] = Field(max_length=5000)


class Evidence(Signal):
    number: int
    key: bool = False


# ---------- RFx-Anatomie ----------
class Passage(Located):
    number: int
    document: str
    location: str = ""
    text: str


class Point(BaseModel):
    text: str
    sources: list[int] = []


class PartResult(BaseModel):
    summary: list[Point] = []
    interpretation: list[Point] = []


class Question(BaseModel):
    topic: str = ""
    issue: str = ""      # was unklar ist
    question: str        # ausformulierte Bieterfrage
    sources: list[int] = []


class AssignRequest(BaseModel):
    document: Name
    sections: list[Section] = Field(min_length=1)
    parts: list[Part] = Field(min_length=1)


class PartRequest(BaseModel):
    """Aufgabe zu einem Anatomie-Teil und seinen Absätzen."""
    name: Name
    verdict: Verdict
    part: Part
    passages: list[Passage] = Field(min_length=1)


class MergeRequest(BaseModel):
    name: Name
    verdict: Verdict
    part: Part
    results: list[PartResult] = Field(min_length=2)


class QuestionRequest(PartRequest):
    known: list[str] = []   # Aussagen aus allen Teilen, damit nichts gefragt wird, was anderswo steht


class QuestionMergeRequest(BaseModel):
    name: Name
    part: Part
    questions: list[Question] = Field(min_length=1)


# ---------- Chat mit den Unterlagen ----------
class ChatPassage(Passage):
    parts: list[str] = []   # Teile der RFx-Anatomie, denen die KI den Absatz zugeordnet hat


class ChatIndexRequest(BaseModel):
    passages: list[Passage] = Field(min_length=1)


class ChatTurn(BaseModel):
    """Frühere Frage mit Antwort."""
    question: str = Field(max_length=2000)
    answer: str = Field("", max_length=20000)


class ChatPart(BaseModel):
    """Teil der RFx-Anatomie, dem die Frage zugeordnet werden kann."""
    id: str = Field(max_length=60)
    name: str = Field(max_length=100)
    description: str = Field("", max_length=2000)


class ChatRequest(BaseModel):
    """Frage zu den Unterlagen. passages: bei der Suche alle Absätze, bei der Antwort die gefundenen."""
    name: Name
    question: str = Field(max_length=2000)
    history: list[ChatTurn] = Field([], max_length=20)
    passages: list[ChatPassage] = Field(min_length=1)
    parts: list[ChatPart] = []     # Teile, denen die Frage zugeordnet werden kann, leer = nicht zuordnen
    only: str = Field("", max_length=60)   # von Hand gewählt: nur in diesem Teil suchen

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Frage eingeben.")


# ---------- Kritische Prüfung und Legal-Kommentare ----------
class Measure(BaseModel):
    kind: str = ""   # vermeiden, vermindern, übertragen, akzeptieren
    text: str


class Finding(BaseModel):
    """Ungünstige Ziffer aus der kritischen Prüfung."""
    clause: str = ""     # Ziffer, z. B. "§ 7 Abs. 2"; leer, wenn sie nicht im Text steht
    topic: str = ""
    risk: Risk
    topics: list[str] = []   # Themen aus den Regeln der Risiko-Ampel, die auf die Ziffer zutreffen
    issue: str
    measures: list[Measure] = []
    quote: str = ""      # geprüftes wörtliches Zitat
    sources: list[int] = []


class LegalPoint(Located):
    """Einwand aus einem früheren Legal-Kommentar."""
    topic: str = ""
    objection: str = Field(min_length=1)
    position: str = ""        # was Legal stattdessen verlangt hat
    quote: str = ""
    location: str = ""
    organisation: str = ""    # für die Herkunftsangabe beim Abgleich
    document: str = ""


class LegalDocument(BaseModel):
    organisation: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=1000)
    points: list[LegalPoint] = Field(min_length=1, max_length=5000)

    @field_validator("organisation")
    @classmethod
    def organisation_not_blank(cls, v: str) -> str:
        return not_blank(v, "Bitte eine Organisation angeben.")


class Prediction(Finding):
    """Erwarteter Einspruch von Legal. risk ist hier die Wahrscheinlichkeit, issue das Risiko."""
    objection: str = ""
    precedents: list[LegalPoint] = []


class PredictRequest(BaseModel):
    name: Name
    part: Part
    passages: list[Passage] = Field(min_length=1)
    points: list[LegalPoint] = Field(min_length=1)


# ---------- Überblick und Übersicht ----------
class OverviewRequest(BaseModel):
    name: Name
    verdict: Verdict
    points: list[Point] = []        # Zusammenfassungen aller Teile
    passages: list[Passage] = []    # Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber


class TenderEntry(BaseModel):
    """Angaben für die Übersicht (TenderIn). Status und Phase gelten wie bei jedem neuen Eintrag (entdeckt, forming)."""
    title: str = Field(min_length=1, max_length=300)
    client: str = Field("", max_length=200)
    source: str = Field("", max_length=200)
    url: str = Field("", max_length=2000)
    deadline: date | None = None
    volume_eur: Amount | None = None
    notes: str = Field("", max_length=10000)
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
    analysis_id: str = Field(max_length=60)


class RunningStep(BaseModel):
    """Aktueller Schritt einer laufenden Auswertung, leer = fertig."""
    step: str = Field(max_length=300)


# ---------- Management-Bericht ----------
class ReportItem(BaseModel):
    label: str = ""
    text: str
    sources: list[int] = []
    unverified: bool = False   # eine Zahl im Eintrag steht in keiner der Quellen


class AnalysisRequest(BaseModel):
    name: Name
    kind: Literal["content", "contract"]
    passages: list[Passage] = Field(min_length=1)


class CondenseRequest(BaseModel):
    name: Name
    key: str = Field(max_length=60)
    items: list[ReportItem] = Field(min_length=1)
    passages: list[Passage] = []


class ReportClause(BaseModel):
    clause: str = ""
    topic: str = ""
    risk: Risk
    issue: str
    quote: str = ""
    measure: str = ""
    reviewed_risk: Risk | None = None   # nur aus der kritischen Prüfung, zählt für die Risiko-Ampel. None = nur von Legal erwartet
    topics: list[str] = []              # zutreffende Themen der Risiko-Ampel
    legal: bool = False   # Legal hat Vergleichbares früher beanstandet
    sources: list[int] = []


class ReportRequest(BaseModel):
    title: Name
    client: str = ""
    verdict: str = ""
    deadline: date | None = None
    volume_eur: Amount | None = None
    content: dict[str, list[ReportItem]] = {}
    contract: dict[str, list[ReportItem]] = {}
    clauses: list[ReportClause] = []
    passages: list[Passage] = []


# ---------- Opportunity File ----------
class OpportunityPart(PartResult):
    id: str
    name: str
    description: str = ""
    numbers: list[int] = []                   # Nummern der zugeordneten Absätze, danach filtert der Chat
    questions: list[Question] | None = None   # None = konnte nicht erstellt werden
    error: str | None = None


class Opportunity(ReportRequest):
    """Alles, was die eigene Seite einer Ausschreibung braucht. content und contract sind verdichtet, details enthält alle Angaben."""
    documents: list[str] = []
    summary: list[Point] = []
    details: dict[str, list[ReportItem]] = {}
    parts: list[OpportunityPart] = []
    warnings: list[str] = []
    review_gaps: list[str] | None = None   # was an der kritischen Prüfung fehlt, leer = vollständig, None = unbekannt (ältere Auswertung)
    reviewed_at: AwareDatetime | None = None   # Beginn der Prüfung, danach richtet sich, welche Regeln galten


class Progress(BaseModel):
    """Bearbeitungsstand zu einem Eintrag der Arbeitsliste oder zu einer Bieterfrage."""
    section: str = Field(max_length=60)
    text: str = Field(min_length=1, max_length=5000)
    done: bool = False
    note: str = Field("", max_length=2000)


# ---------- Export ----------
class ExportPart(PartResult):
    name: str
    questions: list[Question] = []
    findings: list[Finding] | None = None   # None = keine Prüfung vorgesehen oder nicht gelungen
    review_failed: bool = False
    predictions: list[Prediction] | None = None   # None = kein Abgleich mit früheren Kommentaren
    predict_failed: bool = False
    passages: list[Passage] = []
    error: str | None = None


class ExportRequest(BaseModel):
    name: str
    documents: list[str]
    summary: list[Point] = []
    summary_passages: list[Passage] = []
    verdict: str
    reasoning: str
    evidence: list[Evidence] = []
    parts: list[ExportPart] = []
    unassigned: list[Passage] = []
    warnings: list[str] = []
    report: ReportRequest | None = None
