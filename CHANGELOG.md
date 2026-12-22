# Release Notes

Neueste Version oben. Der oberste Abschnitt gehört zur Version in `app/VERSION` und wird nach dem Build als GitHub-Release veröffentlicht.

## 0.5.0 (2026-12-22)

**Neu**
- Zu jedem Build entsteht automatisch eine SBOM, also eine Liste aller Pakete im Image mit Version und Lizenz.
- Release Notes und SBOM erscheinen zu jeder Version als GitHub-Release.

**Behoben**
- Auf dem Handy werden die Details nicht mehr unten abgeschnitten, „Speichern“ ist ohne Scrollen innerhalb der Box erreichbar.
- Bekannte Sicherheitslücken in der Bibliothek starlette durch Aktualisierung geschlossen.

**Intern**
- Code nach Bereichen aufgeteilt und Doppeltes entfernt. Bedienung, Schnittstelle und gespeicherte Daten bleiben gleich.

## 0.4.3 (2026-12-22)

- Favicon im Stil von firefly-ARC.

## 0.4.2 (2026-12-22)

- Auge als Favicon.

## 0.4.1 (2026-12-22)

- Die vier Phasen werden über der Tabelle und in den Details erklärt.

## 0.4.0 (2026-12-22)

- Zwei Abteilungen melden je Ausschreibung zurück, ob sie anbieten wollen oder ablehnen. Die Klarnamen vergibt der Admin.
- Helm-Chart und Argo-CD-Anwendung: Jeder neue Build wird automatisch ausgerollt.

## 0.3.0 (2026-12-21)

- Look von app-portal, Scheinwerfer im Hintergrund entfernt.
- Image wird automatisch getestet und auf Docker Hub hochgeladen.

## 0.2.0 (2026-12-21)

- Tabelle der Ausschreibungen mit Status, Filter, Suche und den Phasen Forming, Storming, Norming und Performing.
- Admin-Ansicht für eigene Felder und Testnutzer.
