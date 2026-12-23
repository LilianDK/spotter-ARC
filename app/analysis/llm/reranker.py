"""Reranker: bewertet Frage und Chunk gemeinsam und sortiert die Treffer der Suche neu (Schnittstelle /rerank wie bei Jina und Cohere)."""
import httpx

from analysis import config
from analysis import tracing


def enabled() -> bool:
    return bool(config.RERANK_MODEL and config.RERANK_BASE_URL)


def headers() -> dict:
    return {"Authorization": f"Bearer {config.RERANK_API_KEY}"} if config.RERANK_API_KEY else {}


async def rerank(question: str, texts: list[str]) -> list[int]:
    """Positionen der Texte, die passendsten zuerst."""
    body = {"model": config.RERANK_MODEL, "query": question, "documents": texts, "top_n": len(texts)}
    with tracing.observe("rerank-chunks", input=tracing.content({"query": question, "documents": texts})) as span:
        async with httpx.AsyncClient(timeout=config.LLM_TIMEOUT, verify=config.LLM_VERIFY_SSL, headers=headers()) as client:
            resp = await client.post(f"{config.RERANK_BASE_URL}/rerank", json=body)
        resp.raise_for_status()
        try:
            scores = {row["index"]: float(row["relevance_score"]) for row in resp.json()["results"]}
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise ValueError("unerwartetes Antwortformat des Rerankers") from exc
        if set(scores) != set(range(len(texts))):
            raise ValueError("Der Reranker hat nicht alle Chunks bewertet")
        order = sorted(scores, key=lambda i: -scores[i])
        span.update(output={"order": order})
    return order
