# Regeln für Änderungen

- Jede Änderung an der App bekommt eine neue Version in `app/VERSION` und oben in `CHANGELOG.md` einen Abschnitt
  `## <Version> (<Datum>)` mit einer kurzen Zusammenfassung der neuen Funktionen und Korrekturen, auf Deutsch und aus Sicht der Nutzer.
- `sbom/spotter-arc.spdx.json` und die Image-Tags im Chart schreibt der Workflow nach jedem Build. Nicht von Hand ändern.
- Python-Abhängigkeiten in `app/requirements.in` ändern und `app/requirements.txt` daraus neu erzeugen (Befehl steht dort).
- Das Repo und das Image sind öffentlich: keine Klarnamen, internen Hostnamen oder Zugangsdaten.
