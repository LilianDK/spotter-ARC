"""Schnittstellen der Analyse unter einem gemeinsamen Pfad. Lesen darf jeder Angemeldete, weitere Rechte nennt jeder Aufruf selbst."""
from fastapi import APIRouter

from analysis import config, extractor_client, steering, tracing
from analysis.api import chat, legal, opportunities, processing, reports, risk, settings
from analysis.llm import client as llm_client
from analysis.llm import embeddings, reranker
from auth import LOGIN_REQUIRED

PREFIX = "/api/analyse"
router = APIRouter(prefix=PREFIX, dependencies=LOGIN_REQUIRED)


@router.get("/health")
async def health():
    """Sind Extractor und KI erreichbar?"""
    return {"tracing": tracing.enabled(), "extractor": await extractor_client.check(), **await llm_client.check(), "chat": await chat_status()}


async def chat_status() -> dict:
    """Modelle der Suche im Chat und Fehler in der Steering-Datei. "off" = nicht eingestellt."""
    embedding = await llm_client.check_model(config.EMBED_BASE_URL, config.EMBED_MODEL, embeddings.headers()) if embeddings.enabled() else "off"
    rerank = await llm_client.check_model(config.RERANK_BASE_URL, config.RERANK_MODEL, reranker.headers()) if reranker.enabled() else "off"
    return {"embed_model": config.EMBED_MODEL, "embedding": embedding, "rerank_model": config.RERANK_MODEL, "reranker": rerank,
            "steering_problems": steering.values.problems}


for module in (settings, processing, chat, legal, reports, opportunities, risk):
    router.include_router(module.router)
