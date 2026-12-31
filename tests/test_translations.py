"""Eingaben in zwei Sprachen über die API."""
import pytest

from test_api import client  # noqa: F401  eigener Datenordner und Anmeldung

import translations

ENGLISH = {"X-Language": "en"}
ANSWERS = {"We need a partner for this": "Dafür brauchen wir einen Partner", "Läuft in zwei Losen ab": "Runs in two lots"}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(translations.worker, "ask", lambda prompt: ANSWERS.get(prompt.split("<text>\n", 2)[-1].rsplit("\n</text>", 1)[0], ""))
    translations.worker.stopped.clear()


def test_notiz_und_eigenes_feld(client):  # noqa: F811
    client.delete("/api/examples")
    field = client.post("/api/fields", json={"name": "Ablauf", "type": "text"}).json()["id"]
    created = client.post("/api/tenders", json={"title": "Portal für die Stadt", "notes": "We need a partner for this", "custom": {field: "Läuft in zwei Losen ab"}},
                          headers=ENGLISH).json()
    path = f"/api/tenders/{created['id']}"
    assert client.get(f"{path}/translations").json()["waiting"] == 2
    german = {**created, "custom": {field: "Läuft in zwei Losen ab"}}
    client.put(path, json=german)
    translations.worker.run_once()
    de, en = client.get("/api/tenders").json()[0], client.get("/api/tenders", headers=ENGLISH).json()[0]
    assert (de["notes"], en["notes"], de["title"], en["title"]) == ("Dafür brauchen wir einen Partner", "We need a partner for this", *["Portal für die Stadt"] * 2)
    log = client.get(f"{path}/translations").json()["log"]
    assert ("en", "Dafür brauchen wir einen Partner", "Admin") in {(e["source"], e["de"], e["user"]) for e in log}
    client.put(path, json=de)   # unverändert gespeichert
    assert client.get("/api/tenders", headers=ENGLISH).json()[0] == en
    client.delete(path)
    translations.worker.run_once()
    assert translations.texts.log(f"tender/{created['id']}") == []
    client.post("/api/logout")
    assert client.get(f"{path}/translations").status_code == 401


def test_notiz_in_der_arbeitsliste(client):  # noqa: F811
    r = client.post("/api/analyse/opportunities", json={"title": "Portal", "client": "Stadt", "verdict": "RFP", "content": {}, "contract": {}})
    assert r.status_code == 201, r.text
    path = f"/api/analyse/opportunities/{r.json()['id']}"
    client.put(f"{path}/progress", json={"section": "a", "text": "b", "done": True, "note": "We need a partner for this"}, headers=ENGLISH)
    translations.worker.run_once()
    assert client.get(path).json()["progress"][0]["note"] == "Dafür brauchen wir einen Partner"
    assert client.get(path, headers=ENGLISH).json()["progress"][0]["note"] == "We need a partner for this"
    assert client.get(f"{path}/translations").json()["log"][0]["user"] == "Admin"
