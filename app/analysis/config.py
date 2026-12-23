"""Konfiguration. Alle Werte kommen aus der Umgebung (.env bzw. Helm-Values und Secret)."""
import os


def _flag(name: str) -> bool:
    """Schalter, der ohne Angabe an ist."""
    return os.getenv(name, "true").lower() == "true"


EXTRACTOR_URL = os.getenv("EXTRACTOR_URL", "http://localhost:8001")

# Sprachmodell (OpenAI-kompatible Schnittstelle)
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
LLM_CHUNK_CHARS = max(2000, int(os.getenv("LLM_CHUNK_CHARS", "12000")))
# "true": sendet response_format (vLLM, Ollama, LM Studio unterstützen das)
LLM_JSON_MODE = _flag("LLM_JSON_MODE")
LLM_VERIFY_SSL = _flag("LLM_VERIFY_SSL")

# Embedding-Modell für den Chat mit den Unterlagen. Leer = nur Stichwortsuche
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
# Leer = derselbe Server und Schlüssel wie beim Sprachmodell. Ein eigener Server bekommt den Schlüssel des Sprachmodells nicht.
EMBED_BASE_URL = os.getenv("EMBED_BASE_URL", "").rstrip("/") or LLM_BASE_URL
EMBED_API_KEY = os.getenv("EMBED_API_KEY", "") or (LLM_API_KEY if EMBED_BASE_URL == LLM_BASE_URL else "")
# Reranker: sortiert die Treffer der Suche neu. Er braucht einen Server mit /rerank (llama.cpp, vLLM, Infinity), Ollama hat das nicht.
# RERANK_BASE_URL leer = ohne Reranker
RERANK_MODEL = os.getenv("RERANK_MODEL", "bge-reranker-v2-m3")
RERANK_BASE_URL = os.getenv("RERANK_BASE_URL", "").rstrip("/")
RERANK_API_KEY = os.getenv("RERANK_API_KEY", "") or (LLM_API_KEY if RERANK_BASE_URL == LLM_BASE_URL else "")
# Stellschrauben für den Chat (Chunks, Overlap, Suche, Token), siehe steering.py
STEERING_FILE = os.getenv("STEERING_FILE", "../charts/spotter-arc/steering.toml")

# Datenordner und Adressen
# Eigener Unterordner, getrennt von Ausschreibungen und Nutzern
DATA_DIR = os.path.join(os.getenv("DATA_DIR", "./data"), "analyse")
# Adresse dieser App hinter einem Proxy, nur nötig, wenn er den Host ändert (Schutz vor fremden Webseiten, origin.py)
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))

# Langfuse-Tracing (optional; aktiv, sobald Public und Secret Key gesetzt sind)
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL", os.getenv("LANGFUSE_HOST", "http://localhost:3000"))
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_ENVIRONMENT", "default")
# false: Dokumenttext, Prompts und Antworten werden nicht an Langfuse übertragen, nur Metadaten
LANGFUSE_LOG_CONTENT = _flag("LANGFUSE_LOG_CONTENT")
TRACING_ENABLED = bool(LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY)
