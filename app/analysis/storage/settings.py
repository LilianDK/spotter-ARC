"""Kriterien, RFx-Anatomie und Prompts. Ein leerer Text setzt jeweils auf den Standard aus defaults.py zurück."""
from analysis import defaults
from analysis.risk import Rules
from analysis.storage.files import DATA, read_json, read_text, write_json, write_text

CRITERIA_FILE = DATA / "criteria.txt"
ANATOMY_FILE = DATA / "anatomy.json"
LEGAL_PROMPT_FILE = DATA / "legal_prompt.txt"
REPORT_PROMPTS_FILE = DATA / "report_prompts.json"
CHAT_PROMPT_FILE = DATA / "chat_prompt.txt"
RISK_RULES_FILE = DATA / "risk_rules.json"
OLD_LLM_FILE = DATA / "llm.json"


def remove_old_llm_settings() -> None:
    """Bis Version 0.2.0 lag hier die KI-Verbindung samt API-Schlüssel im Klartext. Sie wird nicht mehr gebraucht."""
    try:
        OLD_LLM_FILE.unlink(missing_ok=True)
    except OSError as exc:  # die App soll deshalb nicht ausfallen
        print(f"Alte Datei llm.json ließ sich nicht löschen: {exc}", flush=True)


# ---------- Kriterien ----------
def load_criteria() -> str:
    return read_text(CRITERIA_FILE) or defaults.CRITERIA


def save_criteria(text: str) -> None:
    write_text(CRITERIA_FILE, text.strip())


# ---------- RFx-Anatomie ----------
def load_anatomy() -> list[dict]:
    return read_json(ANATOMY_FILE, defaults.PARTS)


def save_anatomy(parts: list[dict]) -> None:
    write_json(ANATOMY_FILE, parts)


def reset_anatomy() -> None:
    ANATOMY_FILE.unlink(missing_ok=True)


# ---------- Risiko-Ampel ----------
def load_risk_rules() -> Rules:
    return Rules(**read_json(RISK_RULES_FILE, {}))


def save_risk_rules(rules: Rules) -> None:
    write_json(RISK_RULES_FILE, rules.model_dump(mode="json"))


# ---------- Abgleich mit Legal-Kommentaren ----------
def load_legal_prompt() -> str:
    return read_text(LEGAL_PROMPT_FILE) or defaults.LEGAL_PROMPT


def save_legal_prompt(text: str) -> None:
    write_text(LEGAL_PROMPT_FILE, text.strip())


# ---------- Chat mit den Unterlagen ----------
def load_chat_prompt() -> str:
    return read_text(CHAT_PROMPT_FILE) or defaults.CHAT_PROMPT


def save_chat_prompt(text: str) -> None:
    write_text(CHAT_PROMPT_FILE, text.strip())


# ---------- Management-Bericht ----------
def load_report_prompts() -> dict[str, str]:
    """Schlüssel des Bestandteils -> Prompt."""
    saved = read_json(REPORT_PROMPTS_FILE, {})
    return {key: saved.get(key) or prompt for sections in defaults.REPORT_SECTIONS.values() for key, (_, prompt) in sections.items()}


def save_report_prompts(prompts: dict[str, str]) -> None:
    write_json(REPORT_PROMPTS_FILE, {key: prompts.get(key, "").strip()
                                     for sections in defaults.REPORT_SECTIONS.values() for key in sections})
