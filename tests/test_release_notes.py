import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_newest_release_notes_match_version():
    version = (ROOT / "app" / "VERSION").read_text(encoding="utf-8").strip()
    newest = re.search(r"^## (\S+) .*\n+(?!## )\S", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    assert newest and newest[1] == version, f"In CHANGELOG.md fehlt oben der Abschnitt für {version}."
