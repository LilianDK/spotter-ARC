# spotter-ARC

Übersicht der Ausschreibungen, die gerade entdeckt und für ein Angebot (Bid) evaluiert werden, mit Analyse der Unterlagen durch ein lokales LLM.
Die Technik folgt quackflow-F14, der Look app-portal (nur dunkel). **Prototyp (0.7.0).**

```
Browser ──► app (FastAPI, :8766) ──► extractor (:8001)   Unterlagen → Text mit Fundstelle
                     ├────────────► lokales LLM /v1/chat/completions und /v1/embeddings
                     └────────────► reranker (llama.cpp, :8080, optional)   Treffer im Chat neu sortieren
```

## Start

```bash
docker login dhi.io            # einmalig, mit einem kostenlosen Docker-Konto
docker compose up -d --build   # http://localhost:8766
```

Die Basis-Images sind [Docker Hardened Images](https://docs.docker.com/dhi/) von `dhi.io`. Die Container laufen ohne Root-Rechte. Unter
Linux ohne Docker Desktop deshalb `APP_USER=<uid>:<gid>` in die `.env` schreiben, passend zum Besitzer von `data/`, sonst kann die App
dort nicht speichern. Dateien einer Version vor 0.11.0 gehören noch root: `sudo chown -R <uid>:<gid> data`.

Ohne Docker:

```bash
pip install -r requirements-dev.txt
(cd app && LOGIN=false DATA_DIR=../data uvicorn main:app --port 8766 --reload)
pytest
```

Für die Analyse zusätzlich in die `.env`: `LLM_BASE_URL` (mit `/v1` am Ende), `LLM_MODEL` und bei Bedarf `LLM_API_KEY`. Ohne Docker läuft
der Extractor getrennt: `(cd extractor && uvicorn main:app --port 8001)`. `tools/mock_llm.py` ersetzt das LLM beim Ausprobieren.

## Analyse der Unterlagen

Der Bereich **Analyse** stammt aus [probe-ARC](https://github.com/LilianDK/probe-ARC), dort sind Ablauf und Grenzen ausführlich beschrieben. In spotter-ARC gilt:

- Der Code liegt in `app/analysis/` und `app/static/analyse/`, alle Aufrufe unter `/api/analyse`.
- „Nur sehen“ liest Auswertungen und stellt Fragen im Chat. „Sehen und anlegen“ wertet Unterlagen aus. Prompts ändern und löschen darf nur der Admin.
- Gespeichert wird unter `analyse/` im Datenordner: Prompts, Legal-Einwände, Berichte und Auswertungen samt ausgelesenem Text, im Klartext und sichtbar
  für alle Nutzer. Die Originaldateien werden nicht gespeichert.
- Eine Auswertung gehört zu höchstens einer Ausschreibung (`analysis_id`). Neue Unterlagen ersetzen sie, Haken und Notizen bleiben.
- **Risiko-Ampel:** Die KI stuft einzelne Ziffern ein und erkennt Themen. Die Farbe rechnet `app/analysis/risk.py` ohne KI aus, nach den
  Regeln unter `#admin-ampel`. Es gilt die erste, die zutrifft: Rot, Gelb, Grün. Grenzwerte wirken sofort, Stufen und neue Themen erst ab
  der nächsten Auswertung. Fehlt etwas an der Prüfung, gibt es kein Grün. Erwartete Einsprüche von Legal zählen nicht mit.
- Eine laufende Auswertung bricht ab, wenn der Tab geschlossen oder neu geladen wird.
- Der Chat braucht ein Embedding-Modell, bei Ollama einmal `ollama pull bge-m3`. Ohne es sucht er nur nach Stichwörtern.
- Stellschrauben für den Chat stehen in [`steering.toml`](charts/spotter-arc/steering.toml), Adresse und Modell der KI in den Helm-Values unter `llm`.
- Ergebnisse stammen von einem Sprachmodell. Es kann Klauseln übersehen und ersetzt keine Rechtsberatung.

### Daten aus probe-ARC übernehmen

Einmalig, sobald Version 0.8.0 läuft. Übernommen werden Prompts, Legal-Einwände, Berichte und Auswertungen. Vorhandenes in spotter-ARC
bleibt unverändert, probe-ARC wird nur gelesen. Danach lassen sich die Auswertungen auf ihrer Seite einer Ausschreibung zuordnen.

```bash
kubectl exec -n probe-arc deploy/probe-arc-app -- tar -c -C /data . \
  | kubectl exec -i -n spotter-arc deploy/spotter-arc-app -- python -m analysis.takeover
```

Eine Risiko-Ampel bekommen übernommene Auswertungen erst, wenn ihre Unterlagen neu ausgewertet werden.

## Docker Hub

Der Workflow `.github/workflows/docker-hub.yml` testet und baut bei jedem Push auf `main` und lädt die Images
`<benutzer>/spotter-arc` und `<benutzer>/spotter-arc-extractor` hoch (Tags `latest` und `sha-…`, bei Git-Tags wie `v1.0.0` auch `1.0.0`). Dafür einmalig das Secret
`DOCKERHUB_TOKEN` unter *Settings > Secrets and variables > Actions* anlegen. Der Benutzername steht im Workflow (`DOCKERHUB_USER`).
Mit demselben Token holt der Workflow die gehärteten Basis-Images von `dhi.io`. Pull Requests aus Forks haben darauf keinen Zugriff, dort
laufen nur die Tests.

Fertiges Image starten:

```bash
docker run -d -p 8766:8000 -e DATA_DIR=/data -e LOGIN=false -v spotter-data:/data <benutzer>/spotter-arc:latest
```

Das Image läuft als Benutzer `nonroot` (65532) und hat weder Shell noch apt, enthält aber pip aus dem Basis-Image. Ein Volume aus einer Version vor 0.11.0 einmal
freigeben: `docker run --rm -v spotter-data:/data alpine chown -R 65532:65532 /data`.

## Release Notes

Neue Funktionen und Korrekturen je Version stehen in [`CHANGELOG.md`](CHANGELOG.md) und, zusammen mit der SBOM, unter *Releases* auf
GitHub. Ein Test schlägt fehl, wenn zur Version in `app/VERSION` der Abschnitt fehlt.

## SBOM

Die SBOM (Software Bill of Materials) listet alle Pakete im Image mit Version und Lizenz, im Format SPDX. Sie entsteht bei jedem
Build automatisch: für beide Architekturen am Image auf Docker Hub, dazu für `linux/amd64` als Datei
[`sbom/spotter-arc.spdx.json`](sbom/spotter-arc.spdx.json), für den Extractor als `sbom/spotter-arc-extractor.spdx.json`. Vom Image lesen:

```bash
docker buildx imagetools inspect <benutzer>/spotter-arc:latest --format '{{ json (index .SBOM "linux/amd64").SPDX }}'
```

Direkte Python-Abhängigkeiten stehen in `app/requirements.in`, alle genauen Versionen in der daraus erzeugten `app/requirements.txt`.

## Kubernetes mit Helm und Argo CD

Push auf `main` → Tests → Image auf Docker Hub → Tag in [`values-prod.yaml`](charts/spotter-arc/values-prod.yaml) → Argo CD synct.
Werte für das Formular in Argo CD:

| Feld | Wert |
|---|---|
| Repository URL | `https://github.com/LilianDK/spotter-ARC` |
| Revision | `main` |
| Path | `charts/spotter-arc` |
| Cluster URL | `https://kubernetes.default.svc` |
| Namespace | derselbe, in dem HTTPRoute und ListenerSet der Plattform liegen |
| Helm → Values Files | `values-prod.yaml` |

Die App läuft im Cluster ohne Anmeldung (`auth.login: false` in `values-prod.yaml`). Soll sie wieder an sein, dort `true` eintragen und
vorher im selben Namespace das Secret mit den Zugangsdaten anlegen. Fehlt es dann, kommt niemand hinein. Nach einer Änderung am Secret
den Pod neu starten.

```bash
kubectl create secret generic spotter-arc-auth -n <namespace> --from-literal=admin-password='<eigenes Passwort>'
```

Braucht die KI einen Schlüssel oder soll Langfuse mitlaufen, kommt ein zweites Secret `spotter-arc-ai` mit `LLM_API_KEY`, `EMBED_API_KEY`,
`RERANK_API_KEY`, `LANGFUSE_PUBLIC_KEY` und `LANGFUSE_SECRET_KEY` dazu, jeweils nur bei Bedarf.

Von außen erreichbar wird die App über eine HTTPRoute der Plattform auf den Service `spotter-arc` (Port 80).
Nennt die Route bei `backendRefs` keinen Namespace, muss der Service im selben Namespace liegen wie die Route.
Unter einem Unterpfad (z. B. `/spotter`) läuft die App, wenn die Route das Präfix entfernt (`URLRewrite` auf `/`).
Die Daten liegen auf einem PVC, deshalb läuft genau ein Pod. Das PVC bleibt erhalten, wenn die App gelöscht wird.
Im Cluster laufen die Container wie bisher als Benutzer 10001 (`charts/spotter-arc/templates/_helpers.tpl`), vorhandene Daten bleiben
lesbar. `kubectl exec … sh` geht nicht mehr, zum Nachsehen dient `kubectl debug`.

## Stand

- Status: Entdeckt, In Evaluierung, Bid, No-Bid. Die Ansicht „Aktuell“ zeigt die ersten beiden.
- Phase je Ausschreibung: Forming, Storming, Norming, Performing (nach Tuckman), unabhängig vom Status.
  Die Erklärungen dazu stehen in `app/static/js/state.js` (`PHASE_HELP`).
- Zwei Abteilungen melden je Ausschreibung zurück, ob sie anbieten wollen oder ablehnen (sonst „Offen“). Alle sehen beide
  Antworten, ändern darf sie nur die eigene Abteilung oder der Admin. Der Status der Ausschreibung bleibt davon unberührt.
  Die Klarnamen vergibt der Admin, sie stehen nur im Datenordner und nie im Code oder Image.
- Admin-Ansicht (`#admin`): Namen der Abteilungen, eigene Felder vom Typ Text, Zahl, Datum, Ja/Nein oder Auswahl, Testnutzer und die Regeln der Risiko-Ampel.
- **Ohne Anmeldung (Prototyp):** Mit `LOGIN=false`, so läuft die App im Cluster und mit Docker Compose, kann jeder, der die Adresse
  erreicht, alles lesen, ändern und löschen. Den Zugang muss dann das Netz begrenzen.
- **Mit Anmeldung:** Ist `LOGIN` nicht `false`, ist ohne Anmeldung nichts lesbar. „Admin“ meldet sich mit `ADMIN_PASSWORD` an und vergibt den Testnutzern
  Passwörter. Anmeldungen gelten 12 Stunden und enden bei jedem Neustart. Noch keine zentrale Anmeldung über app-portal.
- Rechte: „Nur sehen“ darf lesen und für die eigene Abteilung antworten. „Sehen und anlegen“ darf zusätzlich Ausschreibungen anlegen und
  ändern sowie Felder anlegen. Alles andere, auch Löschen, darf nur der Admin. Er kann die Rechte über „Ansicht als“ ausprobieren.
- Andere Systeme legen Ausschreibungen mit `POST /api/tenders` und dem Header `Authorization: Bearer <INTAKE_TOKEN>` an. Der Schlüssel
  steht im Secret unter `intake-token` und erlaubt nur diesen einen Aufruf. Ohne Anmeldung wird er nicht geprüft.
- „Datei aus probe-ARC“ legt aus einer dort heruntergeladenen Datei (ab probe-ARC 0.16.0) eine Ausschreibung an. Eine direkte Verbindung ist nicht nötig.
  Gibt es den Titel schon, wird nichts angelegt.
- Einträge werden von Hand gepflegt und in `data/*.json` gespeichert.
- Beim ersten Start erscheinen erfundene, als „Beispiel“ gekennzeichnete Einträge.
- Noch nicht enthalten: Anbindung an eine Datenquelle, zentrale Anmeldung.
