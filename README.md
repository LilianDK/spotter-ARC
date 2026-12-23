# spotter-ARC

Übersicht der Ausschreibungen, die gerade entdeckt und für ein Angebot (Bid) evaluiert werden.
Die Technik folgt quackflow-F14, der Look app-portal (nur dunkel). **Erster Entwurf (0.6.0).**

## Start

```bash
echo "ADMIN_PASSWORD=<eigenes Passwort>" > .env   # wird nicht eingecheckt
docker compose up -d --build                     # http://localhost:8766, anmelden als „Admin“
```

Ohne Docker:

```bash
pip install -r requirements-dev.txt
(cd app && ADMIN_PASSWORD=<eigenes Passwort> DATA_DIR=../data uvicorn main:app --port 8766 --reload)
pytest
```

## Docker Hub

Der Workflow `.github/workflows/docker-hub.yml` testet und baut bei jedem Push auf `main` und lädt das Image als
`<benutzer>/spotter-arc` hoch (Tags `latest` und `sha-…`, bei Git-Tags wie `v1.0.0` auch `1.0.0`). Dafür einmalig das Secret
`DOCKERHUB_TOKEN` unter *Settings > Secrets and variables > Actions* anlegen. Der Benutzername steht im Workflow (`DOCKERHUB_USER`).

Fertiges Image starten:

```bash
docker run -d -p 8766:8000 -e DATA_DIR=/data -e ADMIN_PASSWORD=<eigenes Passwort> -v spotter-data:/data <benutzer>/spotter-arc:latest
```

## Release Notes

Neue Funktionen und Korrekturen je Version stehen in [`CHANGELOG.md`](CHANGELOG.md) und, zusammen mit der SBOM, unter *Releases* auf
GitHub. Ein Test schlägt fehl, wenn zur Version in `app/VERSION` der Abschnitt fehlt.

## SBOM

Die SBOM (Software Bill of Materials) listet alle Pakete im Image mit Version und Lizenz, im Format SPDX. Sie entsteht bei jedem
Build automatisch: für beide Architekturen am Image auf Docker Hub, dazu für `linux/amd64` als Datei
[`sbom/spotter-arc.spdx.json`](sbom/spotter-arc.spdx.json). Vom Image lesen:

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

**Vor dem ersten Start** im selben Namespace das Secret mit den Zugangsdaten anlegen. Ohne dieses Secret startet die App, lässt aber
niemanden hinein. Nach einer Änderung am Secret den Pod neu starten.

```bash
kubectl create secret generic spotter-arc-auth -n <namespace> --from-literal=admin-password='<eigenes Passwort>'
```

Von außen erreichbar wird die App über eine HTTPRoute der Plattform auf den Service `spotter-arc` (Port 80).
Nennt die Route bei `backendRefs` keinen Namespace, muss der Service im selben Namespace liegen wie die Route.
Unter einem Unterpfad (z. B. `/spotter`) läuft die App, wenn die Route das Präfix entfernt (`URLRewrite` auf `/`).
Die Daten liegen auf einem PVC, deshalb läuft genau ein Pod. Das PVC bleibt erhalten, wenn die App gelöscht wird.

## Stand

- Status: Entdeckt, In Evaluierung, Bid, No-Bid. Die Ansicht „Aktuell“ zeigt die ersten beiden.
- Phase je Ausschreibung: Forming, Storming, Norming, Performing (nach Tuckman), unabhängig vom Status.
  Die Erklärungen dazu stehen in `app/static/js/state.js` (`PHASE_HELP`).
- Zwei Abteilungen melden je Ausschreibung zurück, ob sie anbieten wollen oder ablehnen (sonst „Offen“). Alle sehen beide
  Antworten, ändern darf sie nur die eigene Abteilung oder der Admin. Der Status der Ausschreibung bleibt davon unberührt.
  Die Klarnamen vergibt der Admin, sie stehen nur im Datenordner und nie im Code oder Image.
- Admin-Ansicht (`#admin`): Namen der Abteilungen, eigene Felder vom Typ Text, Zahl, Datum, Ja/Nein oder Auswahl, dazu Testnutzer.
- **Anmeldung (Prototyp):** Ohne Anmeldung ist nichts lesbar. „Admin“ meldet sich mit `ADMIN_PASSWORD` an und vergibt den Testnutzern
  Passwörter. Anmeldungen gelten 12 Stunden und enden bei jedem Neustart. Noch keine zentrale Anmeldung über app-portal.
- Rechte: „Nur sehen“ darf lesen und für die eigene Abteilung antworten. „Sehen und anlegen“ darf zusätzlich Ausschreibungen anlegen und
  ändern sowie Felder anlegen. Alles andere, auch Löschen, darf nur der Admin. Er kann die Rechte über „Ansicht als“ ausprobieren.
- Andere Systeme legen Ausschreibungen mit `POST /api/tenders` und dem Header `Authorization: Bearer <INTAKE_TOKEN>` an. Der Schlüssel
  steht im Secret unter `intake-token` und erlaubt nur diesen einen Aufruf.
- Einträge werden von Hand gepflegt und in `data/*.json` gespeichert.
- Beim ersten Start erscheinen erfundene, als „Beispiel“ gekennzeichnete Einträge.
- Noch nicht enthalten: Anbindung an eine Datenquelle, zentrale Anmeldung.
