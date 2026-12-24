import pytest
from fastapi.testclient import TestClient

import auth
import main
import store

PASSWORD = "nur-fuer-tests"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATA_DIR", tmp_path)
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    monkeypatch.setattr(auth, "_failures", {})
    client = TestClient(main.app)
    assert login(client, "admin").status_code == 200
    return client


def login(client, name, password=PASSWORD):
    return client.post("/api/login", json={"name": name, "password": password})


def test_first_start_shows_marked_examples(client):
    tenders = client.get("/api/tenders").json()
    assert tenders and all(t["example"] for t in tenders)


def test_create_update_delete(client):
    created = client.post("/api/tenders", json={"title": " Neu ", "url": "https://example.org"}).json()
    assert created["title"] == "Neu" and created["status"] == "entdeckt" and not created["example"]
    path = f"/api/tenders/{created['id']}"
    changed = client.put(path, json={**created, "status": "evaluierung"}).json()
    assert changed["status"] == "evaluierung" and changed["id"] == created["id"]
    assert changed in client.get("/api/tenders").json()
    assert client.delete(path).status_code == 204
    assert client.delete(path).status_code == 404
    assert client.put(path, json=created).status_code == 404


def test_remove_examples_keeps_own_entries(client):
    created = client.post("/api/tenders", json={"title": "Echt"}).json()
    assert client.delete("/api/examples").status_code == 204
    assert client.get("/api/tenders").json() == [created]


@pytest.mark.parametrize("body", [
    {"title": "  "}, {"title": "x", "url": "javascript:alert(1)"},
    {"title": "x", "status": "unbekannt"}, {"title": "x", "volume_eur": -1},
])
def test_rejects_invalid_input(client, body):
    assert client.post("/api/tenders", json=body).status_code == 422


def as_user(user_id):
    return {"X-Test-User": user_id}


def test_phase_defaults_to_forming_and_excludes_adjourning(client):
    assert client.post("/api/tenders", json={"title": "x"}).json()["phase"] == "forming"
    assert client.post("/api/tenders", json={"title": "x", "phase": "performing"}).status_code == 201
    assert client.post("/api/tenders", json={"title": "x", "phase": "adjourning"}).status_code == 422


def test_field_rights(client):
    body = {"name": "Region"}
    assert client.post("/api/fields", json=body, headers=as_user("test-sehen")).status_code == 403
    assert client.post("/api/fields", json=body, headers=as_user("unbekannt")).status_code == 403
    field = client.post("/api/fields", json=body, headers=as_user("test-anlegen")).json()
    assert client.get("/api/fields", headers=as_user("test-sehen")).json() == [field]
    path = f"/api/fields/{field['id']}"
    assert client.put(path, json=body, headers=as_user("test-anlegen")).status_code == 403
    assert client.delete(path, headers=as_user("test-anlegen")).status_code == 403
    assert client.put(path, json={"name": "Land"}).json()["name"] == "Land"
    assert client.post("/api/fields", json={"name": "land"}).status_code == 400


@pytest.mark.parametrize("type_, good, bad", [
    ("text", "abc", 5), ("number", 0, "5"), ("date", "2026-01-31", "2026-02-31"),
    ("boolean", False, "ja"), ("select", "A", "C"),
])
def test_custom_values(client, type_, good, bad):
    field = client.post("/api/fields", json={"name": "F", "type": type_, "options": ["A", "B"]}).json()
    body = {"title": "x", "custom": {field["id"]: good}}
    tender = client.post("/api/tenders", json=body).json()
    assert tender["custom"] == {field["id"]: good}
    assert client.post("/api/tenders", json={"title": "x", "custom": {field["id"]: bad}}).status_code == 400
    client.delete(f"/api/fields/{field['id']}")
    assert all(t["custom"] == {} for t in client.get("/api/tenders").json())


def test_removed_option_keeps_existing_value(client):
    field = client.post("/api/fields", json={"name": "F", "type": "select", "options": ["A", "B"]}).json()
    t = client.post("/api/tenders", json={"title": "x", "custom": {field["id"]: "A"}}).json()
    client.put(f"/api/fields/{field['id']}", json={"name": "F", "options": ["B"]})
    assert client.put(f"/api/tenders/{t['id']}", json={**t, "title": "y"}).json()["custom"] == {field["id"]: "A"}


def test_only_admin_manages_users(client):
    body = {"name": "Neu", "right": "anlegen"}
    assert client.post("/api/users", json=body, headers=as_user("test-anlegen")).status_code == 403
    assert client.post("/api/users", json={"name": "Neu", "right": "admin"}).status_code == 422
    user = client.post("/api/users", json=body).json()
    path = f"/api/users/{user['id']}"
    assert client.put(path, json={"name": "Neu", "right": "sehen"}).json()["right"] == "sehen"
    assert client.post("/api/fields", json={"name": "F"}, headers=as_user(user["id"])).status_code == 403
    assert client.delete(path).status_code == 204
    assert client.delete("/api/users/admin").status_code == 404


def test_departments_vote_only_for_themselves(client):
    t = client.post("/api/tenders", json={"title": "x"}).json()
    assert t["votes"] == {}
    path = f"/api/tenders/{t['id']}/votes/"
    yes, no = {"vote": "anbieten"}, {"vote": "ablehnen"}
    assert client.put(path + "abteilung-1", json=yes, headers=as_user("test-sehen")).status_code == 200
    assert client.put(path + "abteilung-2", json=yes, headers=as_user("test-sehen")).status_code == 403
    voted = client.put(path + "abteilung-2", json=no, headers=as_user("test-anlegen")).json()
    assert voted["votes"] == {"abteilung-1": "anbieten", "abteilung-2": "ablehnen"}
    # Bearbeiten der Ausschreibung ändert die Rückmeldungen nicht, auch nicht mit mitgeschicktem votes
    assert client.put(f"/api/tenders/{t['id']}", json={**t, "title": "y"}).json()["votes"] == voted["votes"]
    assert client.put(path + "abteilung-1", json={"vote": None}).json()["votes"] == {"abteilung-2": "ablehnen"}
    assert client.put(path + "abteilung-3", json=yes).status_code == 404
    assert client.put(path + "abteilung-1", json={"vote": "vielleicht"}).status_code == 422
    assert client.put(path + "abteilung-1", json={}).status_code == 422


def test_admin_names_departments(client):
    path = "/api/departments/abteilung-1"
    assert client.put(path, json={"name": "A"}, headers=as_user("test-sehen")).status_code == 403
    assert client.put(path, json={"name": "abteilung 2"}).status_code == 400
    assert client.put(path, json={"name": " Klarname "}).json() == {"id": "abteilung-1", "name": "Klarname"}
    assert [d["name"] for d in client.get("/api/departments").json()] == ["Klarname", "Abteilung 2"]
    assert client.post("/api/users", json={"name": "N", "department": "abteilung-9"}).status_code == 400


def test_reads_data_from_before_departments(client, tmp_path):
    (tmp_path / "tenders.json").write_text('[{"id": "alt", "title": "Alt", "discovered": "2026-12-01"}]', encoding="utf-8")
    (tmp_path / "users.json").write_text('[{"id": "u", "name": "U", "right": "sehen"}]', encoding="utf-8")
    assert client.get("/api/tenders").json()[0]["votes"] == {}
    assert client.get("/api/users").json()[1]["department"] is None
    vote = client.put("/api/tenders/alt/votes/abteilung-1", json={"vote": "anbieten"}, headers=as_user("u"))
    assert vote.status_code == 403


# ---------- Anmeldung und Rechte ----------
OPEN = {("GET", "/healthz"), ("GET", "/api/health"), ("POST", "/api/login"), ("POST", "/api/logout")}


def api_calls():
    """Alle Aufrufe aus der Schnittstellenbeschreibung, damit auch neue Aufrufe geprüft werden."""
    return [(method.upper(), path) for path, methods in main.app.openapi()["paths"].items() for method in methods]


def test_everything_needs_login(client):
    calls = api_calls()
    assert len(calls) > 15 and OPEN <= set(calls)
    client.cookies.clear()
    for method, path in set(calls) - OPEN:
        for headers in ({}, as_user("admin"), {"Cookie": "spotter_session=falsch"}, {"Authorization": "Bearer "}):
            assert client.request(method, path, json={}, headers=headers).status_code == 401, (method, path)


def new_client(client, name, right="sehen", department=None):
    """Zweiter Browser, angemeldet als neuer Testnutzer."""
    body = {"name": name, "right": right, "department": department, "password": PASSWORD}
    user = client.post("/api/users", json=body).json()
    other = TestClient(main.app)
    assert login(other, name).json()["id"] == user["id"]
    return other, user


def test_login_and_logout(client):
    assert login(TestClient(main.app), "admin", "falsch").status_code == 401
    assert login(TestClient(main.app), "Testnutzer (sehen)").status_code == 401   # noch kein Passwort
    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/tenders").status_code == 401


def test_no_admin_login_without_configured_password(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    assert login(TestClient(main.app), "admin", "").status_code == 401


def test_too_many_failures_are_blocked(client):
    other = TestClient(main.app)
    assert [login(other, "X", "falsch").status_code for _ in range(11)] == [401] * 10 + [429]
    assert login(other, "admin").status_code == 200


def test_cookie_is_protected(client):
    cookie = TestClient(main.app).post("/api/login", json={"name": "admin", "password": PASSWORD},
                                       headers={"X-Forwarded-Proto": "https"}).headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie and "path=" not in cookie


def test_password_never_leaves_the_app(client, tmp_path):
    other, user = new_client(client, "Neu")
    assert user["has_password"] and set(user) == {"id", "name", "right", "department", "has_password"}
    assert PASSWORD not in (tmp_path / "users.json").read_text(encoding="utf-8")
    assert "hash" not in client.get("/api/users").text
    assert other.get("/api/users").json() == [user]   # andere Nutzer sieht nur der Admin


def test_new_password_or_deletion_ends_sessions(client):
    other, user = new_client(client, "Neu")
    path = f"/api/users/{user['id']}"
    client.put(path, json={"name": "Neu"})
    assert other.get("/api/tenders").status_code == 200
    client.put(path, json={"name": "Neu", "password": "ein-anderes-passwort"})
    assert other.get("/api/tenders").status_code == 401
    assert login(other, "neu", "ein-anderes-passwort").status_code == 200
    client.delete(path)
    assert other.get("/api/tenders").status_code == 401


def test_tender_rights(client):
    t = client.get("/api/tenders").json()[0]
    path = f"/api/tenders/{t['id']}"
    viewer, _ = new_client(client, "Sehen")
    editor, _ = new_client(client, "Anlegen", "anlegen")
    assert viewer.get("/api/tenders").status_code == 200
    assert viewer.post("/api/tenders", json={"title": "x"}).status_code == 403
    assert viewer.put(path, json=t).status_code == 403
    assert editor.post("/api/tenders", json={"title": "x"}).status_code == 201
    assert editor.put(path, json=t).status_code == 200
    for other in (viewer, editor):
        assert other.delete(path).status_code == 403
        assert other.delete("/api/examples").status_code == 403
        assert other.delete(path, headers=as_user("admin")).status_code == 403   # Header macht niemanden zum Admin
    assert client.delete(path).status_code == 204


def test_other_system_may_only_create_tenders(client, monkeypatch):
    system, headers = TestClient(main.app), {"Authorization": "Bearer geheim"}
    assert system.post("/api/tenders", json={"title": "x"}, headers=headers).status_code == 401   # kein Schlüssel eingerichtet
    monkeypatch.setenv("INTAKE_TOKEN", "geheim")
    assert system.post("/api/tenders", json={"title": "x"}, headers=headers).status_code == 201
    assert system.post("/api/tenders", json={"title": "x"}, headers={"Authorization": "Bearer falsch"}).status_code == 401
    assert system.get("/api/tenders", headers=headers).status_code == 401


def test_without_login_everyone_acts_as_admin(client, monkeypatch):
    monkeypatch.setenv("LOGIN", "false")
    monkeypatch.delenv("ADMIN_PASSWORD")   # startet auch ohne Secret
    anyone = TestClient(main.app)
    assert anyone.get("/api/health").json()["login"] is False
    for path in ("/api/tenders", "/api/analyse/anatomy", "/api/analyse/risk/lights"):
        assert anyone.get(path).status_code == 200
    created = anyone.post("/api/tenders", json={"title": "x"}, headers={"Authorization": "Basic vom-proxy"})
    assert created.status_code == 201
    path = f"/api/tenders/{created.json()['id']}"
    assert anyone.delete(path, headers=as_user("test-anlegen")).status_code == 403   # „Ansicht als“ gilt weiter
    assert anyone.delete(path, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403   # fremde Webseite
    assert anyone.delete(path).status_code == 204


@pytest.mark.parametrize("value", [None, "", "true", "falsch"])
def test_login_stays_on_unless_switched_off(client, monkeypatch, value):
    monkeypatch.delenv("LOGIN", raising=False) if value is None else monkeypatch.setenv("LOGIN", value)
    assert TestClient(main.app).get("/api/tenders").status_code == 401
