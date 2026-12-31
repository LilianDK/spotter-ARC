"""Risiko-Ampel einer Ausschreibung: Regeln und Berechnung. Die KI bewertet nur einzelne Ziffern, die Farbe rechnet die App aus.

Es gilt die erste Regel, die zutrifft: Rot, Gelb, Grün. Grün gibt es nur nach einer vollständigen Prüfung, sonst bleibt die Ampel ohne Farbe.
"""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

LEVELS = ("hoch", "mittel", "niedrig")
OLD_ANALYSIS = "Die Auswertung stammt aus einer Version ohne Risiko-Ampel. Bitte die Unterlagen neu auswerten."


class Definitions(BaseModel):
    """Wann die KI eine einzelne Ziffer als hoch, mittel oder niedrig einstuft."""
    model_config = ConfigDict(str_strip_whitespace=True)

    hoch: str = Field("Kann das Projekt wirtschaftlich gefährden oder ein Angebot ausschließen.", min_length=1, max_length=1000)  # wann eine Ziffer als hoch gilt
    mittel: str = Field("Sollte verhandelt oder geklärt werden.", min_length=1, max_length=1000)  # wann eine Ziffer als mittel gilt
    niedrig: str = Field("Ungünstig, aber üblich.", min_length=1, max_length=1000)  # wann eine Ziffer als niedrig gilt


class Topic(BaseModel):
    """Thema, das die Ampel anhebt, egal wie die KI die Ziffer einstuft."""
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=200)  # Name des Themas, z. B. "Haftung ohne Obergrenze"
    level: Literal["hoch", "mittel"]  # so hoch steht die Ampel mindestens, hoch = Rot, mittel = Gelb


Count = Annotated[int, Field(ge=1, le=999)]


class RulesIn(BaseModel):
    definitions: Definitions = Field(default_factory=Definitions)  # Beschreibung der drei Risikostufen für die KI
    topics: list[Topic] = Field(max_length=30, default_factory=lambda: [
        Topic(name="Haftung ohne Obergrenze", level="hoch"),
        Topic(name="Vertragsstrafe ohne Obergrenze", level="hoch"),
        Topic(name="Preisbindung über mehr als zwei Jahre", level="mittel"),
    ])  # Themen, die die Ampel anheben
    red_high: Count = 1        # Rot ab so vielen Ziffern mit Risiko hoch
    red_medium: Count = 5      # Rot ab so vielen Ziffern mit Risiko mittel
    yellow_medium: Count = 1   # Gelb ab so vielen Ziffern mit Risiko mittel

    @field_validator("topics")
    @classmethod
    def unique_names(cls, topics: list[Topic]) -> list[Topic]:
        if len({t.name.casefold() for t in topics}) < len(topics):
            raise ValueError("Jedes Thema darf nur einmal vorkommen.")
        return topics


class Rules(RulesIn):
    changed: datetime | None = None         # letzte Änderung, None = Standard
    review_changed: datetime | None = None  # letzte Änderung an Stufen oder Themen, sie gelten erst ab der nächsten Analyse


def review_text(rules: Rules) -> str:
    """Stufen und Themen für die kritische Prüfung durch die KI."""
    levels = "\n".join(f"- {level}: {getattr(rules.definitions, level)}" for level in LEVELS)
    topics = "\n".join(f"{i}. {t.name}" for i, t in enumerate(rules.topics, 1)) or "keine"
    return f"RISIKOSTUFEN (nur diese gelten):\n{levels}\n\nTHEMEN:\n{topics}"


def risk_source(data: dict) -> dict:
    """Was die Ampel aus einer gespeicherten Auswertung braucht."""
    # Einsprüche, die nur Legal erwarten lässt, haben kein geprüftes Risiko und zählen nicht mit
    return {"clauses": [{"clause": c.get("clause", ""), "topic": c.get("topic", ""), "topics": c.get("topics", []), "risk": c.get("reviewed_risk")}
                        for c in data.get("clauses", [])],
            "gaps": data.get("review_gaps"), "reviewed_at": data.get("reviewed_at")}


def _names(clauses: list[dict]) -> str:
    return ", ".join(dict.fromkeys(c["clause"] or c["topic"] or "Ziffer ohne Nummer" for c in clauses))


def _reasons(level: str, clauses: list[dict], counts: dict[str, int], rules: Rules) -> list[str]:
    """Warum die Ampel mindestens auf dieser Stufe steht. Leer = keine Regel trifft zu."""
    reasons = []
    for topic in rules.topics:
        hits = [c for c in clauses if topic.name in c["topics"]]
        if topic.level == level and hits:
            reasons.append(f"Thema „{topic.name}“ gefunden: {_names(hits)}")
    limits = [("hoch", rules.red_high), ("mittel", rules.red_medium)] if level == "hoch" else [("mittel", rules.yellow_medium)]
    color = "Rot" if level == "hoch" else "Gelb"
    reasons += [f'{counts[risk]} {"Ziffer" if counts[risk] == 1 else "Ziffern"} mit Risiko {risk}, {color} gilt ab {limit}'
                for risk, limit in limits if counts[risk] >= limit]
    return reasons


def light(source: dict, rules: Rules) -> dict:
    """Ampel mit Begründung. level None = ohne Farbe, gaps = was an der Prüfung fehlt."""
    clauses = [c for c in source["clauses"] if c["risk"]]
    counts = {level: sum(c["risk"] == level for c in clauses) for level in LEVELS}
    gaps = [OLD_ANALYSIS] if source["gaps"] is None else source["gaps"]
    level, reasons = None, []
    for candidate in ("hoch", "mittel"):
        reasons = _reasons(candidate, clauses, counts, rules)
        if reasons:
            level = candidate
            break
    if not level and not gaps:
        level, reasons = "niedrig", ["Die Prüfung war vollständig, keine Regel für Rot oder Gelb trifft zu"]
    reviewed = source["reviewed_at"]
    outdated = bool(rules.review_changed and (not reviewed or datetime.fromisoformat(reviewed) < rules.review_changed))
    return {"level": level, "counts": counts, "reasons": reasons, "gaps": gaps, "outdated": outdated}
