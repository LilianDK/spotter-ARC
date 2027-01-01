"""Unterlagen aus ZIP-Archiven holen (auch aus Unterordnern und verschachtelten ZIPs)."""
import io
import zipfile
import zlib
from pathlib import PurePosixPath

DOC_TYPES = (".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".json")
MAX_FILES = 500                       # höchstens so viele Dateien pro Archiv
MAX_DEPTH = 2                         # ZIPs im ZIP bis zu dieser Tiefe öffnen
MAX_TOTAL_BYTES = 100 * 1024 * 1024   # entpackte Gesamtgröße, schützt den Arbeitsspeicher


def files_from_zip(data: bytes, max_file_bytes: int) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Gibt (Liste von (Pfad, Inhalt), Liste übersprungener Dateien mit Grund) zurück.
    Wirft ValueError, wenn das Archiv kein gültiges ZIP ist."""
    files: list[tuple[str, bytes]] = []
    skipped: list[str] = []
    total = 0

    def walk(zf: zipfile.ZipFile, prefix: str, depth: int) -> None:
        nonlocal total
        for info in zf.infolist():
            name, lower = info.filename, info.filename.lower()
            if info.is_dir() or name.startswith("__MACOSX/") or PurePosixPath(name).name.startswith("."):
                continue  # Ordner und versteckte Hilfsdateien
            path = prefix + name
            is_zip = lower.endswith(".zip")
            if is_zip and depth >= MAX_DEPTH:
                skipped.append(f"{path} (zu tief verschachtelt)")
            elif not is_zip and not lower.endswith(DOC_TYPES):
                skipped.append(f"{path} (Dateityp nicht unterstützt)")
            elif info.file_size > max_file_bytes:
                skipped.append(f"{path} (größer als {max_file_bytes // (1024 * 1024)} MB)")
            elif total + info.file_size > MAX_TOTAL_BYTES:
                skipped.append(f"{path} (Archiv entpackt größer als {MAX_TOTAL_BYTES // (1024 * 1024)} MB)")
            elif len(files) >= MAX_FILES:
                skipped.append(f"{path} (mehr als {MAX_FILES} Dateien)")
            else:
                try:
                    content = zf.read(info)
                except RuntimeError:
                    skipped.append(f"{path} (passwortgeschützt)")
                    continue
                except (zipfile.BadZipFile, NotImplementedError, zlib.error, EOFError):
                    skipped.append(f"{path} (beschädigt)")
                    continue
                total += len(content)
                if not is_zip:
                    files.append((path, content))
                    continue
                try:
                    inner = zipfile.ZipFile(io.BytesIO(content))
                except zipfile.BadZipFile:
                    skipped.append(f"{path} (kein gültiges ZIP-Archiv)")
                    continue
                walk(inner, path + "/", depth + 1)

    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Die Datei ist kein gültiges ZIP-Archiv.")
    walk(archive, "", 0)
    return files, skipped
