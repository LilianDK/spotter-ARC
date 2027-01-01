"""Tests für das Auslesen der Dateien."""
import importlib.util
import io
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

spec = importlib.util.spec_from_file_location("extractor_main", Path(__file__).parents[1] / "extractor" / "main.py")
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)
client = TestClient(extractor.app)


def pdf_with_comment(contents: bytes) -> bytes:
    """Kleinste PDF-Datei mit einer Textzeile und einem Kommentar darauf."""
    stream = b"BT /F1 12 Tf 72 700 Td (Strafe je Tag) Tj ET"
    objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>/Annots[6 0 R]>>",
               b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
               b"<</Type/Annot/Subtype/Highlight/Rect[70 690 300 715]/T(Geheimname)/Contents<%s>>>" % contents.hex().encode()]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(out)
    out += b"xref\n0 7\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer<</Size 7/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % xref


@pytest.mark.parametrize("contents", ["Pönale prüfen!".encode("latin-1"), b"\xfe\xff" + "Pönale prüfen!".encode("utf-16-be"),
                                      b"\xef\xbb\xbf" + "Pönale prüfen!".encode()])
def test_pdf_comment_text_and_marked_words(contents):
    r = client.post("/extract", files={"file": ("a.pdf", pdf_with_comment(contents))}).json()
    assert r["sections"][0] == {"label": "Seite 1", "text": "Strafe je Tag"}
    assert r["comments"] == [{"label": "Seite 1, Kommentar", "text": "Markierte Stelle: „Strafe je Tag“\nKommentar: Pönale prüfen!"}]


def test_docx_uses_headings_as_location():
    d = Document()
    d.add_heading("Haftung", 1)
    d.add_paragraph("Text")
    out = io.BytesIO()
    d.save(out)
    r = client.post("/extract", files={"file": ("a.docx", out.getvalue())}).json()
    assert r["sections"] == [{"label": "Abschnitt „Haftung“", "text": "Haftung\nText"}] and r["comments"] == []


def test_unreadable_files_are_reported():
    assert client.post("/extract", files={"file": ("a.pdf", b"kaputt")}).status_code == 422
    assert client.post("/extract", files={"file": ("a.exe", b"x")}).status_code == 400
    assert client.post("/extract", files={"file": ("a.json", b"{kaputt")}).status_code == 422


def read_json(data: bytes) -> list[dict]:
    return client.post("/extract", files={"file": ("a.JSON", data)}).json()["sections"]


def test_json_lines_carry_their_path():
    data = """{"Titel": "Wartung", "Wert": 1200.50, "leer": null, "Lose": [{"Frist": "31.03."}, {"Option": true, "Orte": ["Köln", "Bonn"]}], "Nichts": []}"""
    expected = [{"label": "", "text": "Titel: Wartung\nWert: 1200.50"},
                {"label": "Abschnitt „Lose“", "text": "Lose > 1 > Frist: 31.03.\nLose > 2 > Option: ja\nLose > 2 > Orte > 1: Köln\nLose > 2 > Orte > 2: Bonn"}]
    assert all(read_json(data.encode(encoding)) == expected for encoding in ("utf-8", "utf-8-sig", "utf-16", "cp1252"))


def test_json_list_and_single_value():
    assert read_json(b'[{"a": 1}, {}, "x"]') == [{"label": "Eintrag 1", "text": "a: 1"}, {"label": "Eintrag 3", "text": "x"}]
    assert read_json(b'"nur Text"') == [{"label": "", "text": "nur Text"}] and read_json(b"{}") == []


def test_json_is_limited(monkeypatch):
    nested = b'{"a":' * 50000 + b"1" + b"}" * 50000
    assert client.post("/extract", files={"file": ("a.json", nested)}).status_code == 422
    monkeypatch.setattr(extractor, "MAX_JSON_CHARS", 10)
    assert client.post("/extract", files={"file": ("a.json", b'{"Lose": ["eins", "zwei"]}')}).status_code == 422
