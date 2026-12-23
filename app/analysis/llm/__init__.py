"""Aufgaben für das lokale Sprachmodell. Jede Funktion baut die Anfrage, prüft die Antwort und liefert fertige Daten.

  client          Verbindung zum KI-Server (OpenAI-kompatibel), Fehlertexte
  answers         gemeinsame Bausteine: Antwortschemas, Anfragetexte, Prüfung der Antworten
  classification  Textstellen für RFI oder RFP suchen, Ausschreibung einstufen
  anatomy         Absätze den Teilen zuordnen, Zusammenfassung und Deutung je Teil
  findings        ungünstige Ziffern prüfen
  legal           Einwände aus alten Kommentaren lesen, Einsprüche vorhersagen
  questions       Bieterfragen formulieren
  embeddings      Vektoren für die Suche im Chat berechnen
  reranker        Treffer der Suche im Chat neu sortieren
  chat            Fragen zu den Unterlagen aus gefundenen Textstellen beantworten
  overview        worum es geht, mit Titel, Auftraggeber, Frist und Volumen
  report          Angaben für den Management-Bericht sammeln und verdichten
"""
