"""Embeddings über die OpenAI-kompatible Schnittstelle. Die Vektoren bleiben nur im Arbeitsspeicher, nach einem Neustart
werden sie bei Bedarf neu berechnet. Text und Vektoren der Unterlagen landen so nie auf der Festplatte."""
import hashlib
import math
from array import array
from collections import OrderedDict

import httpx

from analysis import config
from analysis import tracing

BATCH = 32             # Texte je Anfrage
MAX_CACHED = 30000     # so viele Vektoren bleiben höchstens im Speicher (bei 1024 Werten rund 130 MB)

_cache: OrderedDict[bytes, array] = OrderedDict()


def enabled() -> bool:
    return bool(config.EMBED_MODEL)


def _key(text: str) -> bytes:
    return hashlib.sha256(f"{config.EMBED_MODEL}\n{text}".encode()).digest()


def missing(texts: list[str]) -> list[str]:
    """Texte ohne Vektor im Speicher, jeder einmal."""
    return [t for t in dict.fromkeys(texts) if _key(t) not in _cache]


async def embed(texts: list[str]) -> list[array]:
    """Vektoren der Länge 1 zu allen Texten. Berechnet nur, was noch nicht im Speicher ist."""
    result = {}
    todo = missing(texts)
    for text in set(texts).difference(todo):
        key = _key(text)
        _cache.move_to_end(key)
        result[text] = _cache[key]
    for start in range(0, len(todo), BATCH):
        batch = todo[start:start + BATCH]
        for text, vector in zip(batch, await _request(batch)):
            result[text] = _cache[_key(text)] = vector
    while len(_cache) > MAX_CACHED:
        _cache.popitem(last=False)
    if len({len(v) for v in result.values()}) > 1:
        raise ValueError("Embeddings haben unterschiedliche Längen")
    return [result[t] for t in texts]


def headers() -> dict:
    return {"Authorization": f"Bearer {config.EMBED_API_KEY}"} if config.EMBED_API_KEY else {}


async def _request(texts: list[str]) -> list[array]:
    with tracing.observe("embed-chunks", as_type="embedding", model=config.EMBED_MODEL, input=tracing.content(texts)) as span:
        async with httpx.AsyncClient(timeout=config.LLM_TIMEOUT, verify=config.LLM_VERIFY_SSL, headers=headers()) as client:
            resp = await client.post(f"{config.EMBED_BASE_URL}/embeddings", json={"model": config.EMBED_MODEL, "input": texts})
        resp.raise_for_status()
        try:
            rows = sorted(resp.json()["data"], key=lambda row: row["index"])
            vectors = [_unit(row["embedding"]) for row in rows]
        except (KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise ValueError("unerwartetes Antwortformat der Embeddings") from exc
        if len(vectors) != len(texts):
            raise ValueError("Anzahl der Embeddings passt nicht zur Anfrage")
        span.update(output={"count": len(vectors)})
    return vectors


def _unit(values: list[float]) -> array:
    length = math.sqrt(math.sumprod(values, values))
    if not length or not math.isfinite(length):
        raise ValueError("leeres Embedding")
    return array("f", (v / length for v in values))
