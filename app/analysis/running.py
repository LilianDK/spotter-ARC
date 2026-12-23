"""Laufende Auswertungen, damit die Übersicht sie zeigen kann. Nur im Arbeitsspeicher, denn die Auswertung steuert der Browser."""
import time

MAX_AGE = 20 * 60   # ohne neue Meldung gilt die Auswertung danach als abgebrochen, z. B. weil die Seite geschlossen wurde
_steps: dict[str, tuple[str, float]] = {}


def report(tender_id: str, step: str) -> None:
    """Aktuellen Schritt merken, leer = fertig."""
    if step:
        _steps[tender_id] = (step, time.monotonic())
    else:
        _steps.pop(tender_id, None)


def current() -> dict[str, str]:
    oldest = time.monotonic() - MAX_AGE
    for tender_id in [t for t, (_, seen) in _steps.items() if seen < oldest]:
        del _steps[tender_id]
    return {tender_id: step for tender_id, (step, _) in _steps.items()}
