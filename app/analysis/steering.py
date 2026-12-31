"""Stellschrauben für den Chat aus der Steering-Datei (charts/spotter-arc/steering.toml). Wird beim Start einmal gelesen."""
import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path

from analysis import config

log = logging.getLogger("spotter-arc.steering")


@dataclass(frozen=True)
class Steering:
    chars_per_token: float = 3.5  # geschätzte Zeichen je Token, damit rechnet die App Token in Text um
    chunk_tokens: int = 400  # Länge eines Chunks in Token
    overlap_tokens: int = 60  # so viele Token vom Ende eines Chunks stehen auch am Anfang des nächsten
    embedding_weight: float = 0.5   # Rest: BM25
    rerank_chunks: int = 20  # so viele Chunks der hybriden Suche sortiert der Reranker neu
    top_chunks: int = 8  # so viele der besten Chunks gehen danach an das Sprachmodell
    opening_tokens: int = 300  # so viele Token vom Anfang der Unterlagen gehen immer mit, 0 = aus
    part_filter: bool = True  # nur in den Teilen der RFx-Anatomie suchen, die zur Frage passen
    min_certainty: float = 0.6  # ab dieser Sicherheit (0 bis 1) zählt ein erkannter Teil
    min_chunks: int = 3  # bleiben weniger Chunks übrig, wird überall gesucht
    min_share: float = 0.2  # ab diesem Textanteil (0 bis 1) gehört ein Chunk zu einem Teil
    context_tokens: int = 3500  # höchstens so viele Token aus den Unterlagen je Frage
    answer_tokens: int = 0       # 0 = keine Grenze
    history_turns: int = 3  # so viele frühere Fragen und Antworten kennt die KI
    problems: tuple[str, ...] = ()  # Meldungen zu ungültigen Werten in der Steering-Datei

    def chars(self, tokens: int) -> int:
        return int(tokens * self.chars_per_token)


# Abschnitt und Schlüssel in der Datei -> Feld, kleinster und größter Wert
_KEYS = {
    ("token", "zeichen_je_token"): ("chars_per_token", 1, 10),
    ("chunks", "groesse"): ("chunk_tokens", 50, 8000),
    ("chunks", "overlap"): ("overlap_tokens", 0, 4000),
    ("suche", "gewicht_embeddings"): ("embedding_weight", 0, 1),
    ("suche", "top_reranker"): ("rerank_chunks", 1, 200),
    ("suche", "top_llm"): ("top_chunks", 1, 100),
    ("suche", "anfang"): ("opening_tokens", 0, 4000),
    ("anatomie", "filter"): ("part_filter", False, True),
    ("anatomie", "mindestsicherheit"): ("min_certainty", 0, 1),
    ("anatomie", "mindest_chunks"): ("min_chunks", 1, 1000),
    ("anatomie", "mindestanteil"): ("min_share", 0, 1),
    ("antwort", "kontext"): ("context_tokens", 500, 200000),
    ("antwort", "laenge"): ("answer_tokens", 0, 100000),
    ("antwort", "fruehere_fragen"): ("history_turns", 0, 20),
}


def _valid(value, default, low, high) -> bool:
    if isinstance(default, bool) or isinstance(value, bool):
        return isinstance(default, bool) and isinstance(value, bool)
    kinds = (int, float) if isinstance(default, float) else int
    return isinstance(value, kinds) and low <= value <= high


def parse(text: str) -> Steering:
    """Datei lesen. Ungültiges wird durch den Standard ersetzt und unter problems genannt, damit ein Tippfehler die App nicht stoppt."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return Steering(problems=(f"Datei nicht lesbar ({exc})",))
    values, problems = {}, []
    for section, entries in data.items():
        for key, value in (entries.items() if isinstance(entries, dict) else [("", entries)]):
            name = f"{section}.{key}" if key else section
            if (section, key) not in _KEYS:
                problems.append(f"{name} ist unbekannt")
                continue
            field, low, high = _KEYS[section, key]
            if _valid(value, getattr(Steering, field), low, high):
                values[field] = value
            else:
                problems.append(f"{name} = {value} ist ungültig (erlaubt: " + ("true oder false" if high is True else f"{low} bis {high}") + ")")
    result = Steering(**values)
    if result.overlap_tokens > result.chunk_tokens // 2:
        problems.append("chunks.overlap ist größer als die halbe chunks.groesse, es gilt die Hälfte")
        values["overlap_tokens"] = result.chunk_tokens // 2
    if result.rerank_chunks < result.top_chunks:
        problems.append("suche.top_reranker ist kleiner als suche.top_llm, es gilt der Wert von top_llm")
        values["rerank_chunks"] = result.top_chunks
    return Steering(**values, problems=tuple(problems))


def _load() -> Steering:
    try:
        result = parse(Path(config.STEERING_FILE).read_text(encoding="utf-8"))
    except FileNotFoundError:
        log.info("Keine Steering-Datei unter %s, es gelten die Standardwerte.", config.STEERING_FILE)
        return Steering()
    except (OSError, UnicodeDecodeError) as exc:
        result = Steering(problems=(f"Datei nicht lesbar ({exc.__class__.__name__})",))
    for problem in result.problems:
        log.warning("Steering-Datei: %s", problem)
    return result


values = _load()
