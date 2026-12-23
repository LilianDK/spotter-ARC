"""Risiko-Ampel: Regeln, Begründung und Verbindung von Ausschreibung und Auswertung."""
import pytest
from fastapi.testclient import TestClient

import main
from analysis import running
from analysis.llm import client as llm_client
from analysis.risk import Rules, light
from analysis.storage.settings import RISK_RULES_FILE

client = TestClient(main.app)
API = "/api/analyse"


@pytest.fixture(autouse=True)
def admin():
    """Jeder Test beginnt als angemeldeter Admin mit den Standardregeln."""
    RISK_RULES_FILE.unlink(missing_ok=True)
    assert client.post("/api/login", json={"name": "Admin", "password": "nur-fuer-tests"}).status_code == 200


def source(*risks, topics=(), gaps=()):
    return {"clauses": [{"clause": f"§ {i}", "topic": "T", "risk": risk, "topics": list(topics)} for i, risk in enumerate(risks, 1)],
            "gaps": None if gaps is None else list(gaps), "reviewed_at": None}


@pytest.mark.parametrize("given, level", [
    (source("hoch"), "hoch"), (source(*["mittel"] * 5), "hoch"), (source(*["mittel"] * 4), "mittel"),
    (source("niedrig"), "niedrig"), (source(), "niedrig"),
    (source("niedrig", topics=["Haftung ohne Obergrenze"]), "hoch"),
    (source("niedrig", topics=["Preisbindung über mehr als zwei Jahre"]), "mittel"),
    (source("niedrig", topics=["Entferntes Thema"]), "niedrig"),
    (source(None), "niedrig"),                                      # nur von Legal erwartet, zählt nicht
    (source("niedrig", gaps=["a.pdf"]), None), (source(gaps=None), None),   # Grün nur nach vollständiger Prüfung
    (source("hoch", gaps=["a.pdf"]), "hoch"),
])
def test_first_matching_rule_sets_the_level(given, level):
    result = light(given, Rules())
    assert result["level"] == level and (result["reasons"] or result["gaps"])


def test_reasons_name_clauses_and_limits():
    given = source("hoch", "hoch", topics=["Haftung ohne Obergrenze"])
    assert light(given, Rules())["reasons"] == ["Thema „Haftung ohne Obergrenze“ gefunden: § 1, § 2", "2 Ziffern mit Risiko hoch, Rot gilt ab 1"]


def saved(**extra):
    body = {"title": "Rahmenvertrag", "verdict": "RFP", "review_gaps": [], "reviewed_at": "2020-01-01T00:00:00Z", "summary": [{"text": "Kurz"}],
            "clauses": [{"clause": "§ 7", "risk": "mittel", "reviewed_risk": "mittel", "issue": "P"}],
            "parts": [{"id": "vertrag", "name": "Vertrag", "questions": [{"question": "Offen?"}, {"question": "Geklärt?"}]}], **extra}
    return client.post(f"{API}/opportunities", json=body).json()["id"]


def test_rules_apply_at_once_and_can_be_previewed():
    file = saved()
    tender = client.post(f"{API}/tender", json={"title": "Mit Auswertung", "analysis_id": file}).json()
    assert tender["analysis_id"] == file
    now = client.get(f"{API}/risk/lights").json()
    assert now["lights"][file]["level"] == "mittel" and now["rules_changed"] is None and not now["lights"][file]["outdated"]
    rules = {**client.get(f"{API}/risk/rules").json()["default"], "red_medium": 1}
    assert {"title": "Mit Auswertung", "before": "mittel", "after": "hoch"} in client.post(f"{API}/risk/preview", json=rules).json()
    assert client.get(f"{API}/risk/lights").json()["lights"][file]["level"] == "mittel"   # die Vorschau speichert nichts
    client.put(f"{API}/risk/rules", json=rules)
    now = client.get(f"{API}/risk/lights").json()
    assert now["lights"][file]["level"] == "hoch" and now["rules_changed"] and not now["lights"][file]["outdated"]
    # Themen und Stufen gelten erst ab der nächsten Auswertung, das steht dann dabei
    client.put(f"{API}/risk/rules", json={**rules, "topics": []})
    assert client.get(f"{API}/risk/lights").json()["lights"][file]["outdated"]


@pytest.mark.parametrize("change", [{"red_high": 0}, {"topics": [{"name": "A", "level": "hoch"}, {"name": "a", "level": "mittel"}]},
                                    {"definitions": {"hoch": " "}}])
def test_rules_reject_invalid_input(change):
    assert client.put(f"{API}/risk/rules", json=change).status_code == 422


def test_everyone_sees_the_rules():
    assert client.get(f"{API}/risk/rules", headers={"X-Test-User": "test-sehen"}).status_code == 200


def test_analysis_belongs_to_one_tender():
    file = saved()
    first, second = (client.post("/api/tenders", json={"title": x}).json()["id"] for x in ("Erste", "Zweite"))
    link = {"analysis_id": file}
    assert client.put(f"{API}/tender/{first}/analysis", json=link).json()["analysis_id"] == file
    assert client.put(f"{API}/tender/{second}/analysis", json=link).status_code == 409
    assert client.put(f"{API}/tender/{second}/analysis", json={"analysis_id": "0" * 32}).status_code == 404
    # Bearbeiten der Ausschreibung löst die Verbindung nicht
    assert client.put(f"/api/tenders/{first}", json={"title": "Anders"}).json()["analysis_id"] == file


def test_brief_and_report_come_from_the_saved_analysis():
    file = saved()
    client.put(f"{API}/opportunities/{file}/progress", json={"section": "fragen", "text": "Geklärt?", "done": True})
    brief = client.get(f"{API}/opportunities/{file}/brief").json()
    assert brief["summary"] == ["Kurz"] and brief["questions"] == ["Offen?"] and brief["question_count"] == 1 and brief["clause_count"] == 1
    report = client.get(f"{API}/opportunities/{file}/report")
    assert "Rahmenvertrag" in report.text and "default-src 'none'" in report.headers["content-security-policy"]


def test_running_analysis_is_shown_until_it_ends_or_goes_silent(monkeypatch):
    tender = client.post("/api/tenders", json={"title": "Läuft"}).json()["id"]
    path = f"{API}/tender/{tender}/running"
    shown = lambda: client.get(f"{API}/risk/lights").json()["running"].get(tender)   # noqa: E731
    client.put(path, json={"step": "Einstufen"})
    assert shown() == "Einstufen"
    client.put(path, json={"step": ""})
    assert shown() is None
    client.put(path, json={"step": "Einstufen"})
    monkeypatch.setattr(running, "MAX_AGE", -1)
    assert shown() is None
    assert client.put(f"{API}/tender/gibtsnicht/running", json={"step": "x"}).status_code == 404


def test_review_asks_with_the_rules_and_returns_known_topics(monkeypatch):
    asked = []

    async def ask(_name, _system, user, *_):
        asked.append(user)
        return {"befunde": [{"ziffer": "9", "thema": "Haftung", "risiko": "hoch", "themen": [1, 99], "problem": "P", "massnahmen": [],
                             "zitat": "Der Auftragnehmer haftet unbegrenzt.", "quellen": [1]}]}

    monkeypatch.setattr(llm_client, "ask", ask)
    part = next(p for p in client.get(f"{API}/anatomy").json() if p["id"] == "vertrag")
    found = client.post(f"{API}/review", json={"name": "A", "verdict": "RFP", "part": part, "passages": [
        {"number": 1, "document": "a", "text": "9 Haftung\nDer Auftragnehmer haftet unbegrenzt."}]}).json()["findings"]
    assert found[0]["topics"] == ["Haftung ohne Obergrenze"]
    assert "Sollte verhandelt oder geklärt werden." in asked[0] and "1. Haftung ohne Obergrenze" in asked[0]
