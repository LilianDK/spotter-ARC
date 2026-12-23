"""Gemeinsame Bausteine der KI-Aufgaben: Antwortschemas, Texte für die Anfrage und Prüfung der Antworten."""
from analysis.passages import place


# ---------- Antwortschemas ----------
def obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def array(items: dict) -> dict:
    return {"type": "array", "items": items}


def choice(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


TEXT = {"type": "string"}
OPTIONAL_TEXT = {"type": ["string", "null"]}
INTEGERS = array({"type": "integer"})
RISKS = ("hoch", "mittel", "niedrig")
RISK = choice(*RISKS)
POINTS = array(obj(text=TEXT, quellen=INTEGERS))   # Aussagen mit Quellennummern


# ---------- Texte für die Anfrage ----------
def header(name: str, verdict: str | None = None, part: dict | None = None) -> str:
    """Kopf der Anfrage: Ausschreibung, Einstufung und Anatomie-Teil, soweit bekannt."""
    return (f'AUSSCHREIBUNG "{name}"' + (f", Einstufung: {verdict}" if verdict is not None else "")
            + (f'\nTEIL: {part["name"]}' if part else ""))


def block(title: str, text: str) -> str:
    """Material aus den Unterlagen, klar vom Auftrag abgegrenzt."""
    return f'{title}:\n"""\n{text}\n"""'


def passage_text(passages: list[dict]) -> str:
    return "\n\n".join(f'[{x["number"]}] ({place(x["document"], x["location"])})\n{x["text"]}' for x in passages)


def point_lines(points: list[dict]) -> str:
    return "\n".join(f'- {p["text"]} (quellen: {p["sources"]})' for p in points)


# ---------- Prüfung der Antworten ----------
def text_of(item: dict, key: str) -> str:
    return str(item.get(key) or "").strip()


def list_of(item: dict, key: str) -> list:
    value = item.get(key)
    return value if isinstance(value, list) else []


def entries(answer: dict, key: str, missing: str) -> list[dict]:
    """Einträge einer verlangten Liste. Fehlt die Liste ganz, ist die Antwort unbrauchbar (ValueError mit dem Text missing)."""
    items = answer.get(key)
    if not isinstance(items, list):
        raise ValueError(missing)
    return [x for x in items if isinstance(x, dict)]


def numbers_of(item: dict, key: str, valid: set[int]) -> list[int]:
    """Nummern ohne Dopplungen und ohne solche, die es nicht gibt."""
    return [n for n in dict.fromkeys(x for x in list_of(item, key) if isinstance(x, int)) if n in valid]


def points_of(answer: dict, key: str, valid: set[int]) -> list[dict]:
    """Aussagen übernehmen. Aussagen ohne gültige Quelle bleiben sichtbar unbelegt."""
    return [{"text": text_of(x, "text"), "sources": numbers_of(x, "quellen", valid)}
            for x in list_of(answer, key) if isinstance(x, dict) and text_of(x, "text")]


def document_of(answer: dict, valid: set[int]) -> dict:
    """Zusammenfassung und Deutung aus einer Antwort lesen. Eines von beiden muss da sein."""
    result = {"summary": points_of(answer, "zusammenfassung", valid), "interpretation": points_of(answer, "deutung", valid)}
    if not any(result.values()):
        raise ValueError("Zusammenfassung und Deutung fehlen.")
    return result


def used_sources(items: list[dict]) -> set[int]:
    return {n for x in items for n in x["sources"]}


def numbers_in(passages: list[dict]) -> set[int]:
    return {x["number"] for x in passages}
