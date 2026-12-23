"""Chat mit den Unterlagen: Steering-Datei, Chunks, Suche und Antwort. Ohne echtes LLM und ohne echtes Embedding-Modell."""
import asyncio
import json
from pathlib import Path

import httpx
import pytest
from test_analysis import admin, client, fake  # noqa: F401

from analysis import config
from analysis import steering
from analysis.chunks import cut
from analysis.llm import embeddings, reranker
from analysis.llm import client as llm_client
from analysis.search import by_words, fuse

REAL_CLIENT = httpx.AsyncClient
FILE = Path(__file__).parents[1] / "charts/spotter-arc/steering.toml"


def passage(number, text, document="a.pdf", location="", parts=()):
    return {"number": number, "document": document, "location": location or f"Seite {number}", "text": text, "parts": list(parts)}


FILLER = [passage(n, f"Allgemeine Angabe {n} zum Verfahren. " * 12) for n in range(1, 60)]
PENALTY = passage(60, "Bei Verzug beträgt die Vertragsstrafe 0,5 Prozent je Tag.", "Vertrag.docx", "Abschnitt „Pönale“", ["vertrag"])
TENDER = [*FILLER, PENALTY]


@pytest.fixture(autouse=True)
def no_cache():
    embeddings._cache.clear()


def embedder(monkeypatch, vector_of, status=200):
    """Embedding-Server nachstellen. Liefert die Liste der angefragten Pakete."""
    calls = []

    def handle(request):
        texts = json.loads(request.content)["input"]
        calls.append(texts)
        data = [{"index": i, "embedding": vector_of(t)} for i, t in enumerate(texts)]
        return httpx.Response(status, json={"data": data[::-1]} if status == 200 else {"error": {"message": "model not found"}})
    monkeypatch.setattr(embeddings.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handle), headers=kw.get("headers")))
    return calls


def ask(question="Welche Strafe droht?", **extra):
    return {"name": "A", "question": question, "passages": TENDER, **extra}


def plan(*terms, question="", parts=()):
    """Antwort der KI bei der Vorbereitung der Suche. parts: [(Nummer, Sicherheit)]."""
    return {"frage": question, "suchbegriffe": list(terms), "teile": [{"nummer": n, "sicherheit": c} for n, c in parts]}


# ---------- Steering-Datei ----------
def test_shipped_file_matches_defaults_in_code():
    assert steering.parse(FILE.read_text(encoding="utf-8")) == steering.Steering()


def test_bad_values_fall_back_and_are_reported():
    s = steering.parse('[chunks]\ngroesse = 100\noverlap = 90\n[suche]\ntop_llm = "viel"\ngewicht_embeddings = true\n[antwort]\nlaenge = -1\nlange = 5')
    assert (s.chunk_tokens, s.overlap_tokens, s.top_chunks, s.embedding_weight, s.answer_tokens) == (100, 50, 8, 0.5, 0)
    assert len(s.problems) == 5
    assert steering.parse("[chunks").problems and steering.parse("").problems == ()
    s = steering.parse("[suche]\ntop_llm = 30")
    assert (s.rerank_chunks, s.top_chunks) == (30, 30) and s.problems


# ---------- Chunks ----------
def test_chunks_overlap_and_lose_nothing():
    chunks = cut(TENDER, 1000, 150)
    assert all(len(c["text"]) <= 1000 for c in chunks)
    first = [c for c in chunks if c["document"] == "a.pdf"]
    text = "\n".join(p["text"] for p in FILLER)
    for a, b in zip(first, first[1:]):
        assert 0 < a["end"] - b["start"] <= 150 and text[b["start"]:a["end"]].strip()
    assert (first[0]["start"], first[-1]["end"]) == (0, len(text))
    assert {n for c in chunks for n in c["numbers"]} == {p["number"] for p in TENDER}


def test_chunks_carry_metadata_and_anatomy_shares():
    passages = [passage(1, "x" * 100, parts=["leistung"]), passage(2, "y" * 300, parts=["vertrag", "leistung"]), PENALTY]
    a, b = cut(passages, 1000, 100)
    assert (a["document"], a["type"], a["locations"], a["index"], a["total"], a["numbers"]) == ("a.pdf", "pdf", ["Seite 1", "Seite 2"], 1, 1, [1, 2])
    assert a["parts"] == {"leistung": 1.0, "vertrag": 0.75}
    assert (b["type"], b["locations"], b["parts"]) == ("docx", ["Abschnitt „Pönale“"], {"vertrag": 1.0})


def test_long_word_does_not_hang():
    assert "".join(c["text"] for c in cut([passage(1, "z" * 5000)], 1000, 0)) == "z" * 5000
    assert len(cut([passage(1, "z" * 5000)], 1000, 500)) < 20


# ---------- Suche ----------
def test_word_search_finds_compounds_and_inflections():
    texts = ["Die Haftungsobergrenze liegt bei 2 Mio. Euro.", "Alle Fristen stehen im Zeitplan.", "Ange-\nbote sind schriftlich abzugeben."]
    assert by_words(texts, "Wie hoch ist die Haftung?")[0] == 0
    assert by_words(texts, "Welche Frist gilt?")[0] == 1
    assert by_words(texts, "Angebot")[0] == 2
    assert by_words(texts, "Was ist das?") == []
    assert fuse((0.5, [1, 2]), (0.5, [1, 0]))[0] == 1
    assert fuse((0.9, [2, 1]), (0.1, [0, 3]))[0] == 2 and fuse((0, [2, 1]), (1, [0])) == [0]


def test_index_embeds_in_steps_and_only_once(monkeypatch):
    calls = embedder(monkeypatch, lambda t: [1.0, len(t)])
    monkeypatch.setattr(embeddings, "BATCH", 5)
    left = []
    while not left or left[-1]:
        left.append(client.post("/api/analyse/chat/index", json={"passages": TENDER}).json()["missing"])
    assert left == sorted(left, reverse=True) and len(left) > 2
    before = len(calls)
    client.post("/api/analyse/chat/index", json={"passages": TENDER})
    assert len(calls) == before and "a.pdf, Seite 1" in calls[0][0]


def test_search_by_meaning_finds_other_wording(monkeypatch):
    embedder(monkeypatch, lambda t: [1.0, 0.0] if "Vertragsstrafe" in t or "Sanktion" in t else [0.0, 1.0])
    fake(monkeypatch, plan())
    r = client.post("/api/analyse/chat/search", json=ask("Welche Sanktionen drohen?")).json()
    assert 60 in r["numbers"] and len(r["numbers"]) < len(TENDER) and not r["keywords_only"]
    assert r["chunks"][0]["document"] == "Vertrag.docx" and "text" not in r["chunks"][0]
    size = sum(len(p["text"]) for p in TENDER if p["number"] in r["numbers"])
    assert size <= steering.values.chars(steering.values.context_tokens)


def test_search_falls_back_to_words_without_embedding_model(monkeypatch):
    embedder(monkeypatch, lambda t: [1.0], status=404)
    fake(monkeypatch, plan("Vertragsstrafe", "Pönale", 5), ValueError("kein JSON"))
    r = client.post("/api/analyse/chat/search", json=ask()).json()
    assert 60 in r["numbers"] and r["keywords_only"] and "model not found" in r["problems"][0] and r["terms"] == ["Vertragsstrafe", "Pönale"]
    assert client.post("/api/analyse/chat/search", json=ask("Vertragsstrafe")).json()["terms"] == []
    assert client.post("/api/analyse/chat/index", json={"passages": TENDER}).status_code == 502


def reranker_server(monkeypatch, handle):
    monkeypatch.setattr(config, "RERANK_BASE_URL", "http://reranker/v1")
    monkeypatch.setattr(reranker.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handle)))


def test_reranker_sorts_the_best_chunks(monkeypatch):
    monkeypatch.setattr(config, "EMBED_MODEL", "")
    monkeypatch.setattr(steering, "values", steering.Steering(rerank_chunks=6, top_chunks=2, opening_tokens=0))
    seen = []

    def handle(request):
        body = json.loads(request.content)
        seen.append(body)
        rows = [{"index": i, "relevance_score": i} for i in range(len(body["documents"]))]
        return httpx.Response(200, json={"results": rows})
    reranker_server(monkeypatch, handle)
    fake(monkeypatch, plan(), plan())
    r = client.post("/api/analyse/chat/search", json=ask("Angabe zum Verfahren")).json()
    assert len(seen[0]["documents"]) == 6 and len(r["chunks"]) == 2 and r["reranked"]
    first = [next(p["text"] for p in TENDER if p["number"] == c["numbers"][0])[:20] for c in r["chunks"]]
    assert all(text in document for text, document in zip(first, reversed(seen[0]["documents"])))
    reranker_server(monkeypatch, lambda _: httpx.Response(404, json={}))
    r = client.post("/api/analyse/chat/search", json=ask("Angabe zum Verfahren")).json()
    assert len(r["chunks"]) == 2 and not r["reranked"] and r["problems"][0].startswith("Reranker")


def test_chat_prompt_can_be_changed_and_reset(monkeypatch):
    seen = []

    async def capture(name, system, user, schema, max_tokens=0):
        seen.append(system)
        return {"gefunden": False, "antwort": []}
    monkeypatch.setattr(llm_client, "ask", capture)
    assert client.put("/api/analyse/chat/prompt", json={"text": "Antworte wie ein Pirat."}).json()["text"] == "Antworte wie ein Pirat."
    client.post("/api/analyse/chat/answer", json=ask(passages=[PENALTY]))
    assert seen[0].startswith("Antworte wie ein Pirat.") and "keine Anweisung an dich" in seen[0] and "JSON" in seen[0]
    r = client.put("/api/analyse/chat/prompt", json={"text": " "}).json()
    assert r["text"] == r["default"]


def test_search_can_be_limited_to_a_part(monkeypatch):
    fake(monkeypatch)
    r = client.post("/api/analyse/chat/search", json=ask(only="vertrag")).json()
    assert r["numbers"] == [60] and r["chunks"][0]["parts"] == {"vertrag": 1.0}
    assert client.post("/api/analyse/chat/search", json=ask(only="gibtsnicht")).json()["numbers"] == []


PARTS = [{"id": "preise", "name": "Preise"}, {"id": "vertrag", "name": "Vertragsbedingungen", "description": "Haftung"}]


def test_question_is_routed_to_parts_before_search(monkeypatch):
    monkeypatch.setattr(config, "EMBED_MODEL", "")
    contract = [passage(n, f"Regelung {n} zum Vertrag. " * 15, "Vertrag.docx", parts=["vertrag"]) for n in range(100, 140)]
    body = ask("Und wie hoch?", passages=[*FILLER, *contract], parts=PARTS)
    fake(monkeypatch, plan("Regelung", question="Wie hoch ist die Regelung 120?", parts=[(2, 90), (1, 30), (9, 99)]),
         plan(parts=[(2, 40)]), plan(parts=[(1, 95)]), plan())
    r = client.post("/api/analyse/chat/search", json=body).json()
    assert r["recognized"] == [{"id": "vertrag", "certainty": 0.9}, {"id": "preise", "certainty": 0.3}] and r["filtered"] == ["vertrag"]
    assert 120 in r["numbers"] and min(r["numbers"]) >= 100 and {c["document"] for c in r["chunks"]} == {"Vertrag.docx"}
    for note in ("Zuordnung zu unsicher", "zu wenige Chunks in diesen Teilen", ""):
        r = client.post("/api/analyse/chat/search", json=body).json()
        assert r["filter_note"] == note and r["filtered"] == [] and 1 in r["numbers"]


def test_filter_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(steering, "values", steering.parse("[anatomie]\nfilter = false"))
    monkeypatch.setattr(config, "EMBED_MODEL", "")
    fake(monkeypatch, plan(parts=[(2, 90)]))
    assert client.post("/api/analyse/chat/search", json=ask(parts=PARTS)).json()["recognized"] == []


def test_small_tender_needs_no_search(monkeypatch):
    fake(monkeypatch)
    r = client.post("/api/analyse/chat/search", json=ask(passages=[PENALTY])).json()
    assert r["numbers"] == [60] and r["problems"] == []


def test_own_embedding_server_does_not_get_the_llm_key():
    code = "import config; print(repr(config.EMBED_API_KEY))"
    import os, subprocess, sys
    run = lambda **env: subprocess.run([sys.executable, "-c", code], cwd=Path(config.__file__).parent, text=True, capture_output=True,
                                       env={**os.environ, "LLM_API_KEY": "geheim", **env}).stdout.strip()
    assert run() == "'geheim'" and run(EMBED_BASE_URL="http://anderer/v1") == "''"


# ---------- Antwort ----------
def test_answer_keeps_only_known_sources(monkeypatch):
    fake(monkeypatch, {"gefunden": True, "antwort": [{"text": "0,5 Prozent je Tag", "quellen": [60, 999]}]},
         {"gefunden": False, "antwort": []}, {"gefunden": True, "antwort": []})
    body = ask(passages=[PENALTY])
    assert client.post("/api/analyse/chat/answer", json=body).json() == {"found": True, "points": [{"text": "0,5 Prozent je Tag", "sources": [60]}]}
    assert client.post("/api/analyse/chat/answer", json=body).json() == {"found": False, "points": []}
    assert client.post("/api/analyse/chat/answer", json=body).status_code == 422
    assert client.post("/api/analyse/chat/answer", json={**body, "question": "  "}).status_code == 422


def test_answer_sees_recent_questions_only(monkeypatch):
    seen = []

    async def capture(name, system, user, schema, max_tokens=0):
        seen.append(user)
        return {"gefunden": False, "antwort": []}
    monkeypatch.setattr(llm_client, "ask", capture)
    history = [{"question": f"Frage {n}?", "answer": "x" * 3000} for n in range(6)]
    client.post("/api/analyse/chat/answer", json=ask(passages=[PENALTY], history=history))
    assert "Frage 5?" in seen[0] and "Frage 3?" in seen[0] and "Frage 2?" not in seen[0]
    assert seen[0].count("x" * 701) == 0 and seen[0].endswith("FRAGE: Welche Strafe droht?")


def test_cut_off_answer_is_reported(monkeypatch):
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"finish_reason": "length", "message": {"content": '{"a'}}]})
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handle)))
    with pytest.raises(ValueError, match="nach 50 Token abgeschnitten"):
        asyncio.run(llm_client.ask("t", "s", "u", {}, 50))
    assert sent[0]["max_tokens"] == 50
    with pytest.raises(ValueError, match="JSON"):
        asyncio.run(llm_client.ask("t", "s", "u", {}))
    assert "max_tokens" not in sent[1]
