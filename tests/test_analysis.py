"""Tests ohne echtes LLM: python -m pytest tests"""
import asyncio
import io
import json
import re
import zipfile
from pathlib import Path

import httpx
import pytest
from docx import Document
from fastapi.testclient import TestClient

import main
import store
from analysis import config
from analysis.archive import files_from_zip
from analysis.llm import client as llm_client
from analysis.storage.files import write_text
from analysis.storage.reports import REPORT_DIR
from analysis.passages import blocks, chunk, locate

client = TestClient(main.app)
API = "/api/analyse"


@pytest.fixture(autouse=True)
def admin():
    """Jeder Test beginnt als angemeldeter Admin."""
    assert client.post("/api/login", json={"name": "Admin", "password": "nur-fuer-tests"}).status_code == 200


SECTIONS = [{"label": "Seite 1", "text": "Die Anfrage ist unver-\nbindlich und dient „nur“ der Information."},
            {"label": "Seite 2", "text": "Ein Zuschlag wird nicht erteilt."}]


def fake(monkeypatch, *answers):
    queue = list(answers)

    async def ask(*_):
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
    monkeypatch.setattr(llm_client, "ask", ask)


def test_locate_returns_original_text_and_page():
    hit = locate('die Anfrage ist unverbindlich und dient "nur" der', SECTIONS)
    assert hit == {"quote": "Die Anfrage ist unver- bindlich und dient „nur“ der", "location": "Seite 1"}
    assert locate("der Information. Ein Zuschlag wird", SECTIONS)["location"] == "Seite 1 bis Seite 2"


def test_locate_rejects_invented_or_tiny_quotes():
    assert locate("Ein Zuschlag wird garantiert erteilt.", SECTIONS) is None
    assert locate("Zuschlag", SECTIONS) is None


def test_blocks_lose_no_text():
    text = "1 Allgemeines\nText A.\n2.1 Fristen\n" + "Ein langer Satz mit Inhalt. " * 200
    items = blocks([{"label": "Seite 1", "text": text}])
    assert "".join("".join(b["text"].split()) for b in items) == "".join(text.split())
    assert items[1]["text"].startswith("2.1 Fristen")
    assert sum(len(c) for c in chunk(items, 2000)) == len(items)


def test_invented_quotes_are_dropped(monkeypatch):
    fake(monkeypatch, {"signale": [
        {"zitat": "Ein Zuschlag wird nicht erteilt.", "richtung": "RFI", "stark": True, "grund": "kein Auftrag"},
        {"zitat": "Das steht nirgends im Dokument.", "richtung": "RFP", "stark": True, "grund": "x"}]})
    r = client.post("/api/analyse/signals", json={"document": "a.pdf", "sections": SECTIONS}).json()
    assert r["rejected"] == 1
    assert [(s["document"], s["location"], s["direction"]) for s in r["signals"]] == [("a.pdf", "Seite 2", "RFI")]


def test_classify_removes_unknown_references(monkeypatch):
    fake(monkeypatch, {"einstufung": "RFP", "begruendung": "Weil [1] und [7].", "belege": [7]})
    s = {"document": "a", "direction": "RFI", "reason": "r", "quote": "Zitat"}
    r = client.post("/api/analyse/classify", json={"name": "A", "signals": [s]}).json()
    assert r["reasoning"] == "Weil [1] und." and r["evidence"][0]["key"]
    assert "Mehrheit" in r["note"]


def test_classify_without_evidence_needs_no_llm(monkeypatch):
    fake(monkeypatch)
    assert client.post("/api/analyse/classify", json={"name": "A", "signals": []}).json()["verdict"] == "unklar"


def test_assign_and_part_ignore_unknown_numbers(monkeypatch):
    parts = client.get("/api/analyse/anatomy").json()
    fake(monkeypatch, {"zuordnung": [{"absatz": 1, "teile": [3, 99, 3]}, {"absatz": 9, "teile": [1]}]},
         {"zusammenfassung": [{"text": "A", "quellen": [5, 6]}], "deutung": [{"text": "B", "quellen": []}]})
    r = client.post("/api/analyse/assign", json={"document": "a", "sections": SECTIONS, "parts": parts}).json()
    assert r["parts"] == [["vertrag"], []]
    r = client.post("/api/analyse/part", json={"name": "A", "verdict": "RFP", "part": parts[0],
                                       "passages": [{"number": 5, "document": "a", "text": "t"}]}).json()
    assert r == {"summary": [{"text": "A", "sources": [5]}], "interpretation": [{"text": "B", "sources": []}]}


def test_questions_keep_only_known_sources(monkeypatch):
    part = client.get("/api/analyse/anatomy").json()[0]
    assert part["question_prompt"]
    fake(monkeypatch, {"fragen": [{"thema": "Frist", "unklar": "u", "frage": "Gilt die Frist?", "quellen": [5, 77]},
                                  {"thema": "leer", "unklar": "", "frage": " ", "quellen": []}]}, {"fragen": []})
    body = {"name": "A", "verdict": "RFP", "part": part, "passages": [{"number": 5, "document": "a", "text": "t"}], "known": ["x"]}
    assert client.post("/api/analyse/questions", json=body).json() == [
        {"topic": "Frist", "issue": "u", "question": "Gilt die Frist?", "sources": [5]}]
    assert client.post("/api/analyse/questions", json=body).json() == []


def test_review_needs_real_quote_and_clause(monkeypatch):
    parts = {p["id"]: p for p in client.get("/api/analyse/anatomy").json()}
    assert "Pönalen" in parts["vertrag"]["review_prompt"] and not parts["preise"].get("review_prompt")
    text = "7.2 Vertragsstrafe\nJe Tag Verzug sind 0,5 Prozent der Auftragssumme fällig."
    base = {"thema": "Pönale", "risiko": "hoch", "problem": "Keine Obergrenze.", "massnahmen": [{"art": "vermindern", "text": "Obergrenze"}], "quellen": [8]}
    fake(monkeypatch, {"befunde": [{**base, "ziffer": "7.2", "zitat": "Je Tag Verzug sind 0,5 Prozent"},
                                   {**base, "ziffer": "§ 5", "zitat": "Je Tag Verzug sind 0,5 Prozent"},
                                   {**base, "ziffer": "7.2", "zitat": "Die Haftung ist völlig unbegrenzt."}]})
    r = client.post("/api/analyse/review", json={"name": "A", "verdict": "RFP", "part": parts["vertrag"], "passages": [
        {"number": 8, "document": "a", "text": "Etwas ganz anderes."}, {"number": 9, "document": "a", "text": text}]}).json()
    assert r["rejected"] == 1
    assert [(f["clause"], f["risk"], f["sources"]) for f in r["findings"]] == [("7.2", "hoch", [9]), ("", "hoch", [9])]


def test_legal_comments_are_stored_per_organisation(monkeypatch):
    fake(monkeypatch, {"einwaende": [{"thema": "Pönale", "einwand": "ohne Obergrenze", "position": "5 Prozent", "zitat": "Ein Zuschlag wird nicht erteilt."},
                                     {"thema": "x", "einwand": "erfunden", "position": None, "zitat": "Das steht nirgends im Dokument."}]})
    r = client.post("/api/analyse/legal/points", json={"document": "alt.pdf", "sections": SECTIONS}).json()
    assert r["rejected"] == 1 and r["points"][0]["location"] == "Seite 2"
    for _ in range(2):   # gleicher Name ersetzt
        state = client.post("/api/analyse/legal/documents", json={"organisation": "Org A", "name": "alt.pdf", "points": r["points"]}).json()
    assert [(o["name"], len(o["documents"])) for o in state["organisations"]] == [("Org A", 1)]
    document_id = state["organisations"][0]["documents"][0]["id"]
    assert client.delete(f"/api/analyse/legal/documents/{document_id}").json()["organisations"] == []
    assert client.delete(f"/api/analyse/legal/documents/{document_id}").status_code == 404


def test_predictions_need_quote_and_precedent(monkeypatch):
    part = client.get("/api/analyse/anatomy").json()[2]
    base = {"ziffer": "7.2", "thema": "Pönale", "wahrscheinlichkeit": "hoch", "einwand": "E", "risiko": "R", "quellen": [9],
            "massnahmen": [{"art": "vermindern", "text": "M"}, {"art": "zaubern", "text": "N"}], "zitat": "Strafe von 0,5 Prozent je Tag"}
    fake(monkeypatch, {"vorhersagen": [{**base, "fruehere": [1, 7]}, {**base, "fruehere": [7]}, {**base, "fruehere": [1], "zitat": "frei erfundener Satz"}]})
    r = client.post("/api/analyse/legal/predict", json={"name": "A", "part": part, "points": [{"objection": "alt", "organisation": "Org A", "document": "alt.pdf"}],
                    "passages": [{"number": 9, "document": "a", "text": "7.2 Strafe von 0,5 Prozent je Tag"}]}).json()
    assert r["rejected"] == 2 and len(r["predictions"]) == 1
    p = r["predictions"][0]
    assert p["clause"] == "7.2" and p["precedents"][0]["organisation"] == "Org A"
    assert p["measures"] == [{"kind": "vermindern", "text": "M"}, {"kind": "", "text": "N"}]


def test_legal_prompt_can_be_changed_and_reset():
    assert client.put("/api/analyse/legal/prompt", json={"text": "Neu"}).json()["prompt"] == "Neu"
    r = client.put("/api/analyse/legal/prompt", json={"text": " "}).json()
    assert r["prompt"] == r["default"]


def report_body(**extra):
    item = {"label": "40 %", "text": "Preis <script>alert(1)</script>", "sources": [4]}
    return {"title": "Titel <b>", "verdict": "RFP", "deadline": "2027-03-12", "content": {"kriterien": [item]},
            "contract": {"kuendigung": [{"label": "Laufzeit", "text": "48 Monate"}], "ungewoehnlich": [{"label": "7.2", "text": "P", "sources": [4]}]},
            "clauses": [{"clause": "7.2", "risk": "hoch", "issue": "P", "quote": "Z", "legal": True, "sources": [4]}],
            "passages": [{"number": 4, "document": "a.pdf", "location": "Seite 9", "text": "Originalstelle"},
                         {"number": 5, "document": "a.pdf", "text": "Unbenutzt"}], **extra}


def test_report_escapes_text_and_lists_used_sources():
    html = client.post("/api/analyse/report", json=report_body()).text
    assert "Preis &lt;script&gt;" in html and "Titel &lt;b&gt;" in html and "<script>alert" not in html
    assert "a.pdf, Seite 9" in html and "Originalstelle" in html and "Unbenutzt" not in html
    assert "12.03.2027" in html and 'width:40%' in html and "ohne Quelle" in html
    assert "risk hoch" in html and "Legal hat Vergleichbares" in html
    assert "http://" not in html and "https://" not in html


def test_old_report_links_keep_working():
    write_text(REPORT_DIR / f"{'a' * 32}.html", "<h1>Alt</h1>")
    page = client.get(f"{API}/berichte/{'a' * 32}.html")
    assert page.status_code == 200 and "default-src 'none'" in page.headers["content-security-policy"]
    assert client.get(API + "/berichte/" + "0" * 32 + ".html").status_code == 404
    assert client.get(API + "/berichte/..%2Fllm.html").status_code == 404


def test_opportunity_file_is_kept_with_its_progress():
    body = {**report_body(), "documents": ["a.pdf"], "details": {"muss": [{"text": "Muss A", "sources": [4]}]},
            "parts": [{"id": "vertrag", "name": "Vertrag", "summary": [{"text": "S", "sources": [4]}]}]}
    path = "/api/analyse/opportunities/" + client.post("/api/analyse/opportunities", json=body).json()["id"]
    assert client.get("/api/analyse/opportunities").json()[0]["title"] == "Titel <b>"
    entry = {"section": "muss", "text": "Muss A", "done": True, "note": "Kim"}
    for done in (False, True):
        assert client.put(path + "/progress", json={**entry, "done": done}).status_code == 200
    # Eine neue Auswertung ersetzt die Angaben, nicht die Notizen
    assert client.put(path, json={**body, "client": "Stadt"}).status_code == 200
    file = client.get(path).json()
    assert file["data"]["client"] == "Stadt" and file["data"]["passages"][0]["text"] == "Originalstelle"
    assert file["progress"] == [entry] and file["titles"]["muss"] == "Muss-Anforderungen"
    client.put(path + "/progress", json={"section": "muss", "text": "Muss A"})
    assert client.get(path).json()["progress"] == []
    assert client.delete(path).json() == []
    assert [client.get(path).status_code, client.put(path, json=body).status_code, client.put(path + "/progress", json=entry).status_code,
            client.delete(path).status_code] == [404] * 4
    assert client.get("/api/analyse/opportunities/..%2Freports").status_code == 404


def test_analysis_flags_numbers_missing_in_source(monkeypatch):
    passages = [{"number": 1, "document": "a", "text": "Abgabe bis 12. März 2027, Preis zählt 40 Prozent."}]
    rows = [{"stichwort": "12.03.2027", "text": "Abgabe", "quellen": [1]}, {"stichwort": "13.03.2027", "text": "Abgabe", "quellen": [1, 8]}]
    fake(monkeypatch, {"termine": rows}, {"eintraege": rows * 5}, {})
    body = {"name": "A", "kind": "content", "passages": passages}
    r = client.post("/api/analyse/report/collect", json=body).json()
    assert [(i["unverified"], i["sources"]) for i in r["termine"]] == [(False, [1]), (True, [1])] and r["muss"] == []
    condensed = client.post("/api/analyse/report/condense", json={"name": "A", "key": "termine", "items": r["termine"], "passages": passages}).json()
    assert len(condensed) == 5
    assert client.post("/api/analyse/report/collect", json=body).status_code == 422
    assert client.post("/api/analyse/report/condense", json={"name": "A", "key": "x", "items": r["termine"]}).status_code == 404


def test_every_report_section_uses_its_own_prompt(monkeypatch):
    prompts = {s["key"]: s["prompt"] for s in client.get("/api/analyse/report/prompts").json()}
    assert len(prompts) == 19 and len(set(prompts.values())) == 19
    client.put("/api/analyse/report/prompts", json={**prompts, "ip": "EIGENER PROMPT"})
    seen = []

    async def ask(name, system, user, schema):
        seen.append(system + user)
        return {"eintraege": [{"stichwort": "", "text": "x", "quellen": []}], "ip": []}
    monkeypatch.setattr(llm_client, "ask", ask)
    client.post("/api/analyse/report/collect", json={"name": "A", "kind": "contract", "passages": [{"number": 1, "document": "a", "text": "t"}]})
    client.post("/api/analyse/report/condense", json={"name": "A", "key": "ip", "items": [{"text": "t"}]})
    client.post("/api/analyse/report/condense", json={"name": "A", "key": "haftung", "items": [{"text": "t"}]})
    assert ["EIGENER PROMPT" in x for x in seen] == [True, True, False]
    assert {s["key"]: s["prompt"] for s in client.put("/api/analyse/report/prompts", json={"ip": ""}).json()} == prompts


def test_overview_checks_deadline_and_sources(monkeypatch):
    answer = {"titel": "T", "auftraggeber": None, "frist": "bald", "frist_quellen": [1], "volumen_eur": -5,
              "zusammenfassung": [{"text": "A", "quellen": [1, 9]}]}
    fake(monkeypatch, answer)
    r = client.post("/api/analyse/overview", json={"name": "A", "verdict": "RFP", "points": [{"text": "x", "sources": [1]}]}).json()
    assert r == {"title": "T", "client": "", "deadline": None, "deadline_sources": [], "volume_eur": None,
                 "summary": [{"text": "A", "sources": [1]}]}


def test_analysed_tender_is_added_once(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    created = client.post(f"{API}/tender", json={"title": "Neu", "deadline": "2027-03-12"})
    assert created.status_code == 201 and created.json()["status"] == "entdeckt"
    assert created.json() in client.get("/api/tenders").json()
    assert client.post(f"{API}/tender", json={"title": "neu"}).status_code == 409
    assert client.post(f"{API}/tender", json={"title": " "}).status_code == 422


# ---------- Anmeldung und Rechte ----------
def calls():
    """Alle Aufrufe der Analyse als (Methode, Pfad)."""
    found = [(m.upper(), path.replace("{", "").replace("}", "")) for path, methods in client.get("/openapi.json").json()["paths"].items()
             if path.startswith(API) for m in methods]
    assert len(found) > 30
    return found


def test_nothing_works_without_login():
    paths = calls()
    client.post("/api/logout")
    assert {client.request(method, path, json={}).status_code for method, path in paths} == {401}


@pytest.mark.parametrize("user, forbidden", [
    ("test-sehen", {"/criteria", "/anatomy", "/tender", "/signals", "/opportunities", "/legal/documents", "/risk/rules", "/risk/preview", "/tender/tender_id/analysis"}),
    ("test-anlegen", {"/criteria", "/anatomy", "/legal/prompt", "/chat/prompt", "/report/prompts", "/risk/rules"}),
])
def test_rights_follow_the_user(user, forbidden):
    headers = {"X-Test-User": user}
    denied = {path.removeprefix(API) for method, path in calls()
              if method != "GET" and client.request(method, path, json={}, headers=headers).status_code == 403}
    assert forbidden <= denied
    assert not {"/chat/search", "/chat/answer", "/report"} & denied   # ansehen und fragen darf jeder
    if user == "test-anlegen":
        assert not {"/tender", "/signals", "/opportunities", "/tender/tender_id/analysis"} & denied
    # Löschen darf nur der Admin
    assert {"/opportunities/opportunity_id", "/legal/documents/document_id"} <= {
        path.removeprefix(API) for method, path in calls() if method == "DELETE"
        and client.request(method, path, headers=headers).status_code == 403}


def test_errors_distinguish_outage_from_bad_answer(monkeypatch):
    body = {"document": "a", "sections": SECTIONS}
    fake(monkeypatch, httpx.ConnectError("x"), {"falsch": 1})
    assert client.post("/api/analyse/signals", json=body).status_code == 502
    assert client.post("/api/analyse/signals", json=body).status_code == 422


def test_llm_client_falls_back_to_plain_json_mode(monkeypatch):
    formats = []

    def handle(request):
        formats.append(json.loads(request.content)["response_format"]["type"])
        if formats[-1] == "json_schema":
            return httpx.Response(400, json={"error": "unbekannt"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '<think>{"x": 0}</think>```json\n{"a": 1}\n```'}}]})
    real = httpx.AsyncClient
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handle), **{**kw, "verify": True}))
    assert asyncio.run(llm_client.ask("test", "system", "user", {})) == {"a": 1}
    assert formats == ["json_schema", "json_object"]


def test_anatomy_can_be_changed_and_reset():
    parts = client.get("/api/analyse/anatomy").json()
    parts[0]["prompt"] = "Neu"
    assert client.put("/api/analyse/anatomy", json=parts).json()[0]["prompt"] == "Neu"
    assert client.get("/api/analyse/anatomy").json()[0]["prompt"] == "Neu"
    assert client.put("/api/analyse/anatomy", json=[parts[0], parts[0]]).status_code == 400
    assert client.delete("/api/analyse/anatomy").json()[0]["prompt"] != "Neu"


def test_llm_connection_comes_only_from_environment():
    assert client.get("/api/analyse/llm-settings").status_code == 404
    # Datei früherer Versionen: darf nicht mehr wirken
    (Path(config.DATA_DIR) / "llm.json").write_text('{"base_url": "http://alt/v1", "model": "alt", "api_key": "geheim"}')
    health = client.get("/api/analyse/health")
    assert health.json()["llm_base_url"] == config.LLM_BASE_URL and "geheim" not in health.text


def test_icons_and_styles_are_served_with_relative_paths():
    for page in ("index.html", "opportunity.html"):
        links = re.findall(r'<link rel="[^"]*(?:icon|stylesheet)"[^>]* href="([^"]+)"', client.get(f"/analyse/{page}").text)
        assert len(links) >= 5 and all(not x.startswith("/") and client.get(f"/analyse/{x}").status_code == 200 for x in links)


def test_every_script_import_is_served():
    root = Path(main.__file__).parent / "static"
    scripts = list(root.rglob("*.js"))
    imports = [(f, x) for f in scripts for x in re.findall(r'^import .*? from "([^"]+)"', f.read_text(encoding="utf-8"), re.M)]
    assert len(imports) > len(scripts)
    for file, target in imports:
        path = (file.parent / target).resolve().relative_to(root.resolve())
        assert client.get(f"/{path.as_posix()}").status_code == 200, f"{file.name} lädt {target}"


def test_old_llm_file_is_removed_on_start():
    old, criteria = (Path(config.DATA_DIR) / name for name in ("llm.json", "criteria.txt"))
    old.write_text('{"api_key": "geheim"}')
    criteria.write_text("Eigene Kriterien")
    with TestClient(main.app):
        assert not old.exists() and criteria.exists()
    with TestClient(main.app):  # auch ohne Datei startet die App
        pass
    criteria.unlink()


def make_zip(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


def test_zip_nested_unsupported_and_too_large():
    data = make_zip({"a/b.pdf": b"x", "daten.JSON": b"{}", "bild.png": b"x", "innen.zip": make_zip({"c.txt": b"y"}), "gross.txt": b"0" * 2000,
                     "__MACOSX/._b.pdf": b"", "defekt.zip": b"kein zip"})
    files, skipped = files_from_zip(data, 1000)
    assert [f[0] for f in files] == ["a/b.pdf", "daten.JSON", "innen.zip/c.txt"]
    assert len(skipped) == 3
    with pytest.raises(ValueError):
        files_from_zip(b"kein zip", 1000)


def test_export_has_folder_per_part_with_sources():
    r = client.post("/api/analyse/export", json={
        "name": "A", "documents": ["a.pdf"], "verdict": "RFP", "reasoning": "Weil [1].", "parts": [
            {"name": "Preise/Vergütung", "summary": [{"text": "Fest\x0bpreis", "sources": [4]}],
             "questions": [{"topic": "T", "issue": "I", "question": "Was gilt?", "sources": [4]}],
             "predictions": [{"clause": "7.2", "risk": "hoch", "issue": "R", "objection": "E", "quote": "Z", "sources": [4],
                              "precedents": [{"organisation": "Org A", "document": "alt.pdf", "objection": "o"}]}],
             "findings": [{"clause": "7.2", "risk": "hoch", "issue": "P", "quote": "Z", "sources": [4]}],
             "passages": [{"number": 4, "document": "a.pdf", "location": "Seite 9", "text": "Originalstelle"}]}]})
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert z.namelist() == ["00 Überblick/Einstufung.docx", "01 Preise_Vergütung/Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Kritische Prüfung Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Legal-Vorhersage Preise_Vergütung.docx",
                            "01 Preise_Vergütung/Fragenkatalog Preise_Vergütung.docx"]
    text = "\n".join(p.text for p in Document(io.BytesIO(z.read(z.namelist()[1]))).paragraphs)
    assert "Festpreis [4]" in text and "a.pdf, Seite 9" in text and "Originalstelle" in text
    row = Document(io.BytesIO(z.read(z.namelist()[4]))).tables[0].rows[1]
    assert [c.text for c in row.cells] == ["1", "T", "I", "Was gilt?", "a.pdf, Seite 9"]


# ---------- Schreibzugriffe fremder Webseiten ----------
@pytest.mark.parametrize("headers, status", [
    ({}, 200),                                                                      # Programm ohne Browser
    ({"Sec-Fetch-Site": "same-origin", "Origin": "https://firma.example"}, 200),    # Proxy hat den Host geändert
    ({"Sec-Fetch-Site": "cross-site", "Origin": "https://fremd.example"}, 403),
    ({"Sec-Fetch-Site": "same-site", "Origin": "https://andere.firma.example"}, 403),
    ({"Origin": "http://testserver"}, 200),                                         # http im internen Netz
    ({"Origin": "http://firma.example", "X-Forwarded-Host": "firma.example"}, 200),
    ({"Origin": "http://fremd.example"}, 403),
    ({"Origin": "null"}, 403),
])
def test_foreign_sites_cannot_write(headers, status):
    assert client.put("/api/analyse/criteria", json={"text": ""}, headers=headers).status_code == status


def test_foreign_links_can_still_open_pages():
    assert client.get("/analyse/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


def test_json_without_content_type_is_rejected():
    r = client.post("/api/analyse/opportunities", content=b'{"title": "Fremd"}')
    assert r.status_code == 422


def test_rejected_certificate_is_named():
    rejected = httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate")
    assert "Zertifikat" in llm_client.error_text(rejected) and "llm.verifySsl" in llm_client.error_text(rejected)
    assert llm_client.error_text(httpx.ConnectError("[Errno 111] Connection refused")) == "KI nicht erreichbar (ConnectError)."
