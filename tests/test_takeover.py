"""Übernahme der Daten aus probe-ARC."""
import io
import tarfile

from analysis import takeover

A, B = "a" * 32, "b" * 32


def archive(files):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text)
            tar.addfile(info, io.BytesIO(text.encode()))
    out.seek(0)
    return out


def test_takes_known_files_and_keeps_existing_ones(tmp_path, monkeypatch):
    data = tmp_path / "analyse"
    monkeypatch.setattr(takeover, "DATA", data)
    (data / "opportunities" / B).mkdir(parents=True)
    (data / "opportunities" / B / "data.json").write_text("neu")
    (data / "criteria.txt").write_text("eigene")
    files = {"./criteria.txt": "alt", "./legal.json": "[]", "./llm.json": "geheim", "./../boese.txt": "x", f"./reports/{A}.html": "<p>",
             f"./opportunities/{A}/data.json": "{}", f"./opportunities/{A}/summary.json": "{}",
             f"./opportunities/{B}/data.json": "alt", f"./opportunities/{B}/progress.json": "alt"}
    taken, kept = takeover.take_over(archive(files))
    assert taken == ["legal.json", f"reports/{A}.html", f"opportunities/{A}/data.json", f"opportunities/{A}/summary.json"]
    assert kept == ["criteria.txt", f"opportunities/{B}/data.json", f"opportunities/{B}/progress.json"]
    assert (data / "criteria.txt").read_text() == "eigene" and not (data / "llm.json").exists() and not (tmp_path / "boese.txt").exists()
    assert not (data / "opportunities" / B / "progress.json").exists()
    assert takeover.take_over(archive(files))[0] == []   # ein zweiter Lauf ändert nichts
