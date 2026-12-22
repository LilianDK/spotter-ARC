"""Startwerte für den ersten Start: Abteilungen, Testnutzer und erfundene Ausschreibungen."""
from datetime import date, timedelta

from models import Department, StoredUser, Tender

A, B = "abteilung-1", "abteilung-2"


def departments() -> list[Department]:
    """Zwei feste Abteilungen. Die Klarnamen vergibt der Admin, sie stehen nur im Datenordner."""
    return [Department(id=A, name="Abteilung 1"), Department(id=B, name="Abteilung 2")]


def users() -> list[StoredUser]:
    return [
        StoredUser(id="test-sehen", name="Testnutzer (sehen)", right="sehen", department=A),
        StoredUser(id="test-anlegen", name="Testnutzer (anlegen)", right="anlegen", department=B),
    ]


def tenders() -> list[Tender]:
    """Erfundene Einträge, damit die Tabelle beim ersten Start nicht leer ist. Alle Daten zählen ab heute."""
    today = date.today()

    def example(number: int, title: str, client: str, found_days_ago: int, due_in_days: int | None = None, **values) -> Tender:
        return Tender(
            id=f"beispiel-{number}", example=True, source="Beispielportal", title=title, client=client,
            discovered=today - timedelta(days=found_days_ago),
            deadline=None if due_in_days is None else today + timedelta(days=due_in_days),
            **values,
        )

    return [
        example(1, "Einführung eines Dokumentenmanagementsystems", "Musterstadt", 12, 5,
                status="evaluierung", phase="norming", votes={A: "anbieten", B: "anbieten"}, volume_eur=480000, owner="Person A",
                notes="Referenzen aus dem öffentlichen Bereich gefordert. Kapazität im Team klären."),
        example(2, "Rahmenvertrag IT-Beratung", "Beispiel-Landesamt", 9, 16,
                status="evaluierung", phase="storming", votes={A: "anbieten", B: "ablehnen"}, volume_eur=1200000, owner="Person B",
                notes="Mehrere Lose. Prüfen, welche Lose passen."),
        example(3, "Relaunch der Unternehmenswebsite", "Muster GmbH", 1, 23, votes={B: "anbieten"}, volume_eur=90000),
        example(4, "Betrieb einer Kubernetes-Plattform", "Beispielwerke AG", 2, 34, notes="Volumen nicht angegeben."),
        example(5, "Schulungen zur Informationssicherheit", "Hochschule Beispielhausen", 0, volume_eur=35000),
        example(6, "Datenplattform für Verkehrsdaten", "Verkehrsverbund Muster", 20, 11,
                status="bid", phase="performing", votes={A: "anbieten", B: "anbieten"}, volume_eur=650000, owner="Person A",
                notes="Angebot wird erstellt."),
        example(7, "Austausch von Netzwerkhardware", "Kreis Beispielland", 15, 8,
                status="no_bid", phase="storming", votes={A: "ablehnen", B: "ablehnen"}, volume_eur=210000, owner="Person B",
                notes="Passt nicht zum Portfolio."),
    ]
