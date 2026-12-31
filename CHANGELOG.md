# Release Notes

Neueste Version oben. Der oberste Abschnitt gehört zur Version in `app/VERSION` und wird nach dem Build als GitHub-Release veröffentlicht.

## 0.11.2 (2026-12-31)

- An der Bedienung ändert sich nichts. Im Quellcode steht jetzt an jedem Datenfeld, was es bedeutet. Der Datenkatalog von KIMS-F14
  liest das dort aus.

## 0.11.1 (2026-12-30)

- Oben auf jeder Seite steht jetzt der Hinweis, dass spotter-ARC ein Prototyp ist und gerade nutzerzentrierte Tests laufen.

## 0.11.0 (2026-12-30)

**Sicherheit**
- App und Extractor laufen jetzt auf gehärteten Basis-Images (Docker Hardened Images). Shell und Debian-Paketverwaltung (apt) fehlen
  darin, das lässt Angreifern weniger Werkzeuge. Pythons pip ist im Basis-Image weiterhin enthalten.
- Beide Images laufen von sich aus ohne Root-Rechte, auch außerhalb des Clusters.

**Gut zu wissen**
- An der Bedienung ändert sich nichts, und im Cluster bleiben gespeicherte Daten erhalten.
- Wer die App selbst mit Docker startet, muss den Datenordner einmal für den neuen Benutzer freigeben (siehe README).

## 0.10.0 (2026-12-30)

**Neu**
- „Datei aus probe-ARC“: Eine in probe-ARC (ab 0.16.0) heruntergeladene Datei hochladen, und die Ausschreibung ist angelegt, mit Auftraggeber,
  Abgabefrist, Volumen, Notiz und Link zum Management-Bericht. Gibt es den Titel schon, öffnet sich der vorhandene Eintrag, und nichts wird geändert.

## 0.9.0 (2026-12-24)

**Geändert**
- spotter-ARC öffnet sich wieder ohne Anmeldung, auch der Bereich Analyse. Gespeicherte Daten bleiben erhalten.
- „Ansicht als“ steht allen zur Verfügung, um die Rechte der Testnutzer auszuprobieren.

**Gut zu wissen**
- Jeder, der die Adresse erreicht, kann alles lesen, ändern und löschen, auch Auswertungen und Legal-Kommentare.
- Die Anmeldung lässt sich mit einer Einstellung wieder einschalten (siehe README).

**Behoben**
- Fremde Webseiten können über den Browser eines Nutzers nichts mehr in der Übersicht ändern. Das galt bisher nur für die Analyse.

## 0.8.0 (2026-12-23)

**Neu**
- Risiko-Ampel in der Tabelle: Jede ausgewertete Ausschreibung zeigt ihr Vertragsrisiko in Rot, Gelb oder Grün. Ohne vollständige Prüfung
  gibt es kein Grün.
- „Warum rot?“ in den Details nennt die gefundenen Themen, Ziffern und Grenzwerte, dazu fehlende Teile der Prüfung.
- Neue Admin-Seite „Risiko-Ampel“: Risikostufen, Themen, die immer zählen, und Grenzwerte, mit Vorschau vor dem Speichern. Ansehen darf die
  Regeln jeder, ändern nur der Admin.
- Auswertungen hängen jetzt an ihrer Ausschreibung. Unterlagen lassen sich direkt aus den Details hochladen, die Tabelle zeigt laufende
  Auswertungen, und die Details zeigen Zusammenfassung, kritische Ziffern und offene Bieterfragen.
- Auf der Seite einer Auswertung stehen Ampel und Rückmeldungen der Abteilungen.
- Daten aus probe-ARC lassen sich mit einem Befehl übernehmen (siehe README), vorhandene Daten bleiben dabei unverändert.

**Geändert**
- Der Management-Bericht zeigt immer den aktuellen Stand der Auswertung. Früher abgelegte Berichte bleiben unter ihrem Link lesbar.
- „Verantwortlich“ steht nicht mehr in der Tabelle, sondern in den Details. Der Admin-Bereich hat Reiter.

**Gut zu wissen**
- Auswertungen aus 0.7.0 und probe-ARC bekommen erst nach einem neuen Upload eine Ampel.
- Die Themen und Grenzwerte sind Startwerte und noch nicht mit Legal abgestimmt.

## 0.7.0 (2026-12-23)

**Neu**
- Die Analyse aus probe-ARC ist jetzt ein Bereich von spotter-ARC, mit derselben Anmeldung: Unterlagen hochladen, RFI oder RFP einstufen,
  Vertragsrisiken, Bieterfragen, Management-Bericht, Opportunity File und Chat mit den Unterlagen.
- Eine ausgewertete Ausschreibung kommt mit „OK“ direkt in die Übersicht.
- Rechte gelten auch hier: „Nur sehen“ liest Auswertungen und stellt Fragen im Chat, „Sehen und anlegen“ wertet Unterlagen aus, Prompts
  ändern und löschen darf nur der Admin.
- Management-Berichte sind nur noch mit Anmeldung lesbar.

**Gut zu wissen**
- Daten aus probe-ARC sind noch nicht übernommen. probe-ARC läuft vorerst weiter.
- Neu im Image: Pakete für Uploads, Word-Dateien, Aufrufe der KI und Langfuse. Das Auslesen der Dateien läuft in einem zweiten Image
  mit eigener SBOM.

## 0.6.0 (2026-12-22)

**Neu**
- Anmeldung mit Name und Passwort. Ohne Anmeldung ist nichts mehr lesbar.
- Der Admin vergibt den Testnutzern Passwörter. „Ansicht als“ gibt es nur noch für den Admin.
- Rechte gelten jetzt auch für Ausschreibungen: „Nur sehen“ liest und antwortet für die eigene Abteilung, „Sehen und anlegen“ bearbeitet
  auch Ausschreibungen, löschen darf nur der Admin.
- Andere Systeme brauchen zum Anlegen von Ausschreibungen einen eigenen Schlüssel.

**Vor dem Update nötig**
- Das Admin-Passwort als Secret `spotter-arc-auth` im Cluster anlegen (siehe README), sonst kommt niemand hinein.

## 0.5.0 (2026-12-22)

**Neu**
- Zu jedem Build entsteht automatisch eine SBOM, also eine Liste aller Pakete im Image mit Version und Lizenz.
- Release Notes und SBOM erscheinen zu jeder Version als GitHub-Release.

**Behoben**
- Auf dem Handy werden die Details nicht mehr unten abgeschnitten, „Speichern“ ist ohne Scrollen innerhalb der Box erreichbar.
- Bekannte Sicherheitslücken in der Bibliothek starlette durch Aktualisierung geschlossen.

**Intern**
- Code nach Bereichen aufgeteilt und Doppeltes entfernt. Bedienung, Schnittstelle und gespeicherte Daten bleiben gleich.

### Alle Funktionen als User Stories

Stand 0.5.0, so formuliert, als würde man sie in Auftrag geben.

**Ausschreibungen im Blick behalten**
1. Als Bid-Team möchte ich alle entdeckten und evaluierten Ausschreibungen in einer Tabelle sehen, damit alle denselben Stand haben.
   - Sichtbar sind Titel, Auftraggeber, Status, Entdeckungsdatum, Phase, Rückmeldungen, Abgabefrist, Volumen und Verantwortliche.
2. Als Nutzer möchte ich nach Status filtern, damit ich nur sehe, was gerade ansteht.
   - Filter: Aktuell, Entdeckt, In Evaluierung, Entschieden, Alle, jeweils mit Anzahl. „Aktuell“ ist voreingestellt.
3. Als Nutzer möchte ich suchen, damit ich eine Ausschreibung schnell finde.
   - Durchsucht werden Titel, Auftraggeber, Quelle, Verantwortliche, Notiz, Phase und eigene Felder.
4. Als Nutzer möchte ich nach jeder Spalte sortieren, damit ich Wichtiges oben habe.
   - Voreingestellt ist die Abgabefrist, leere Werte stehen immer unten.
5. Als Verantwortlicher möchte ich nahende Fristen sofort erkennen, damit ich keine Abgabe verpasse.
   - Die Tabelle zeigt die verbleibenden Tage und hebt Fristen in den nächsten 7 Tagen hervor, außer bei No-Bid.

**Ausschreibungen pflegen**

6. Als Nutzer möchte ich Ausschreibungen anlegen, ansehen und ändern, damit die Übersicht aktuell bleibt.
   - Pflicht ist nur der Titel. Der Link zur Ausschreibung lässt sich direkt öffnen.
7. Als Nutzer möchte ich eine Ausschreibung löschen, ohne es aus Versehen zu tun.
   - Erst der zweite Klick löscht.
8. Als Bid-Team möchte ich den Status Entdeckt, In Evaluierung, Bid oder No-Bid setzen, damit die Entscheidung festgehalten ist.
9. Als Bid-Team möchte ich je Ausschreibung die Phase Forming, Storming, Norming oder Performing setzen, damit klar ist, wie weit die Zusammenarbeit ist.
   - Die Phase ist unabhängig vom Status.
10. Als neuer Nutzer möchte ich die Phasen erklärt bekommen, damit ich sie richtig verwende.
    - Die Erklärung steht über der Tabelle und in den Details.

**Abteilungsübergreifende Transparenz**

11. Als Abteilung möchte ich je Ausschreibung „Anbieten“ oder „Ablehnen“ melden, damit die andere Abteilung unsere Haltung kennt.
    - Ohne Antwort steht dort „Offen“. Die Antwort wird sofort gespeichert und lässt sich zurücknehmen.
12. Als Nutzer möchte ich die Antworten beider Abteilungen in der Tabelle sehen, damit ich nicht nachfragen muss.
13. Als Abteilung möchte ich, dass nur wir selbst oder der Admin unsere Antwort ändern, damit sie verlässlich ist.

**Verwalten**

14. Als Admin möchte ich den zwei Abteilungen Klarnamen geben, damit alle sie wiedererkennen.
    - Die Namen stehen nur in den gespeicherten Daten, nie im Code oder Image.
15. Als Admin möchte ich eigene Felder anlegen, ändern und löschen, damit die Tabelle zu unserem Ablauf passt.
    - Typen: Text, Zahl, Datum, Ja/Nein, Auswahl. Je Feld ist einstellbar, ob es in der Tabelle erscheint.
16. Als Admin möchte ich Testnutzer anlegen, einer Abteilung zuordnen und ihnen das Recht „sehen“ oder „anlegen“ für Felder geben, damit ich Rechte ausprobieren kann.
    - Über „Ansicht als“ wechselt man den Nutzer. Das ist noch keine Anmeldung und schützt keine Daten.

**Bedienung und Betrieb**

17. Als Nutzer möchte ich die Anwendung auch auf dem Handy bedienen, damit ich unterwegs nachsehen kann.
18. Als neuer Nutzer möchte ich beim ersten Start gekennzeichnete Beispiele sehen, damit ich die Tabelle verstehe.
    - Alle Beispiele lassen sich mit einem Klick entfernen.
19. Als anderes System möchte ich Ausschreibungen über eine Schnittstelle anlegen, damit niemand sie abtippen muss.
    - `POST /api/tenders`, Pflicht ist nur `title`.
20. Als Betrieb möchte ich, dass jede Änderung getestet, als Image veröffentlicht und über Argo CD ausgerollt wird, damit Updates ohne Handarbeit ankommen.
21. Als Betrieb möchte ich zu jeder Version Release Notes und eine SBOM, damit ich weiß, was sich geändert hat und was im Image steckt.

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
