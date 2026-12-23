"""Text in Absätze und Pakete teilen, Zitate der KI am Originaltext prüfen."""
import re

MAX_BLOCK = 900   # längere Absätze werden an einem Zeilen- oder Satzende geteilt
MIN_QUOTE = 12    # kürzere Zitate belegen nichts

_SAME = str.maketrans({"„": '"', "“": '"', "”": '"', "«": '"', "»": '"', "’": "'", "‘": "'", "‚": "'",
                       "–": "-", "—": "-", "\u2011": "-", "\u00a0": " "})


# Neuer Absatz: "3.2 Fristen", "§ 5 Haftung", "Artikel 4", "A) Allgemeines"
_HEADING = re.compile(r"^\s*(?:\d{1,2}(?:\.\d{1,2})*\.?\s+[A-ZÄÖÜ]|§\s*\d+|Artikel\s+\d+|[A-Z]\)\s+\S)")


def place(document: str, location: str) -> str:
    """Fundstelle für die Anzeige, z. B. "Vertrag.pdf, Seite 3"."""
    return f"{document}, {location}" if location else document


def _split_long(text: str) -> list[str]:
    parts = []
    while len(text) > MAX_BLOCK:
        window = text[:MAX_BLOCK]
        cut = max(window.rfind(".\n"), window.rfind(". "))
        if cut < MAX_BLOCK // 3:
            cut = max(window.rfind("\n"), window.rfind(" "))
        cut = cut + 1 if cut >= MAX_BLOCK // 3 else MAX_BLOCK
        parts.append(text[:cut].strip())
        text = text[cut:]
    return [p for p in [*parts, text.strip()] if p]


def blocks(sections: list[dict]) -> list[dict]:
    """Seiten bzw. Abschnitte in einzelne Absätze zerlegen. Jeder behält seine Fundstelle."""
    result = []
    for s in sections:
        current: list[str] = []
        paragraphs = [current]
        for line in s["text"].splitlines():
            if not line.strip() or _HEADING.match(line):
                current = []
                paragraphs.append(current)
            if line.strip():
                current.append(line)
        for lines in paragraphs:
            result += [{"label": s["label"], "text": part} for part in _split_long("\n".join(lines))]
    return result


def chunk(items: list[dict], limit: int) -> list[list[dict]]:
    """Absätze zu Paketen von höchstens `limit` Zeichen zusammenfassen."""
    chunks, size = [], 0
    for item in items:
        if not chunks or size + len(item["text"]) > limit:
            chunks.append([])
            size = 0
        chunks[-1].append(item)
        size += len(item["text"])
    return chunks


def _normalize(text: str) -> tuple[str, list[int]]:
    """Schreibweise vereinheitlichen: Umbrüche, Silbentrennung, Anführungszeichen, Groß/klein.
    Liefert zu jedem Zeichen auch die Position im Original."""
    text = text.translate(_SAME)
    out, pos = [], []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\u00ad":  # weiches Trennzeichen
            i += 1
            continue
        if c == "-" and i and text[i - 1].isalpha():  # "Ange-\nbot" -> "Angebot"
            j = i + 1
            while j < len(text) and text[j].isspace():
                j += 1
            if "\n" in text[i:j] and j < len(text) and text[j].islower():
                i = j
                continue
        if c.isspace():
            if out and out[-1] != " ":
                out.append(" ")
                pos.append(i)
        else:
            for f in c.casefold():
                out.append(f)
                pos.append(i)
        i += 1
    return "".join(out), pos


def locate(quote: str, sections: list[dict]) -> dict | None:
    """Zitat wörtlich im Originaltext suchen. Liefert {"quote", "location"} mit dem Text aus dem Dokument
    (nicht dem der KI) oder None, wenn es dort nicht steht."""
    wanted = _normalize(quote.strip().strip("\"'„“”»«").strip())[0].strip()
    if len(wanted) < MIN_QUOTE:
        return None
    full, starts = "", []
    for s in sections:
        starts.append(len(full))
        full += s["text"] + "\n"
    haystack, pos = _normalize(full)
    at = haystack.find(wanted)
    if at < 0:
        return None
    begin, end = pos[at], pos[at + len(wanted) - 1] + 1
    labels = [s["label"] for s, st in zip(sections, starts) if st < end and st + len(s["text"]) > begin and s["label"]]
    labels = list(dict.fromkeys(labels))
    return {"quote": " ".join(full[begin:end].split()), "location": " bis ".join([labels[0], labels[-1]]) if len(labels) > 1
            else "".join(labels)}
