"""Analyse der Unterlagen, übernommen aus probe-ARC. Alle Aufrufe liegen unter /api/analyse und verlangen eine Anmeldung.

Aufbau:
  routes.py            Schnittstellen zusammensetzen, Status der KI
  api/                 Schnittstellen: Einstellungen, Verarbeitung, Chat, Legal-Kommentare, Berichte, Opportunity Files, Risiko-Ampel
  llm/                 Aufgaben für das lokale Sprachmodell
  storage/             Dateien im Datenordner (Unterordner analyse/)
  defaults.py          Standardtexte: Kriterien, Anatomie-Teile und Prompts
  passages.py          Text in Abschnitte teilen, Zitate am Original prüfen
  risk.py              Risiko-Ampel: Regeln und Berechnung ohne KI
  running.py           laufende Auswertungen für die Übersicht
  steering.py          Stellschrauben für den Chat aus der Steering-Datei
  chunks.py            Unterlagen für die Suche in überlappende Chunks schneiden
  search.py            Chunks zu einer Frage suchen
  archive.py           Unterlagen aus ZIP-Archiven holen
  export.py, word.py   Ausgabedokumente als Word-Dateien in Ordnern (ZIP)
  report_html.py       Management-Bericht als HTML (Aussehen: templates/)
  takeover.py          Daten aus probe-ARC einmalig übernehmen
  origin.py            Schreibzugriffe fremder Webseiten ablehnen
  extractor_client.py  Aufrufe an den Extractor-Microservice
"""
