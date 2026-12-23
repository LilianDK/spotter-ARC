"""Vor dem Import der App: eigener Datenordner und Admin-Passwort für die Tests."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["ADMIN_PASSWORD"] = "nur-fuer-tests"
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))
