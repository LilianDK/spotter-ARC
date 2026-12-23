"""Daten aus probe-ARC einmalig übernehmen. Liest ein tar-Archiv von probe-ARCs Datenordner aus der Standardeingabe:

  kubectl exec deploy/probe-arc-app -- tar -c -C /data . | kubectl exec -i deploy/spotter-arc-app -- python -m analysis.takeover

Was es in spotter-ARC schon gibt, bleibt unverändert. Der Aufruf lässt sich deshalb gefahrlos wiederholen, probe-ARC wird nur gelesen.
"""
import re
import sys
import tarfile
from typing import BinaryIO

from analysis.storage.files import DATA

# Nur bekannte Dateien. Die alte llm.json mit dem API-Schlüssel im Klartext gehört ausdrücklich nicht dazu
KNOWN = re.compile(r"(criteria\.txt|anatomy\.json|legal_prompt\.txt|report_prompts\.json|chat_prompt\.txt|legal\.json"
                   r"|reports/[0-9a-f]{32}\.html|opportunities/[0-9a-f]{32}/(data|summary|progress)\.json)")


def take_over(stream: BinaryIO) -> tuple[list[str], list[str]]:
    """Liefert (übernommene, schon vorhandene) Dateien."""
    taken, kept = [], []
    existing = {f.name for f in (DATA / "opportunities").glob("*")}   # eine Auswertung ganz oder gar nicht, nie gemischt
    with tarfile.open(fileobj=stream, mode="r|*") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if not member.isfile() or not KNOWN.fullmatch(name):
                continue
            target = DATA / name
            if target.exists() or (name.startswith("opportunities/") and target.parent.name in existing):
                kept.append(name)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(f"{target.name}.tmp")
            tmp.write_bytes(archive.extractfile(member).read())
            tmp.replace(target)
            taken.append(name)
    return taken, kept


def main() -> None:
    taken, kept = take_over(sys.stdin.buffer)
    for title, names in (("Übernommen", taken), ("Schon vorhanden, nicht verändert", kept)):
        files = [n for n in names if "/" not in n]
        reports = sum(n.startswith("reports/") for n in names)
        analyses = len({n.split("/")[1] for n in names if n.startswith("opportunities/")})
        print(f"{title}: {analyses} Auswertungen, {reports} Berichte, Einstellungen: {', '.join(files) or 'keine'}")


if __name__ == "__main__":
    main()
