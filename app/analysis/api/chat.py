"""Chat mit den Unterlagen. Einlesen, Suchen und Antworten sind eigene Aufrufe, damit keiner zu lange dauert."""
from fastapi import APIRouter

from analysis import defaults
from analysis.api.common import dump, run_llm
from analysis.llm import chat
from analysis.models import ChatIndexRequest, ChatRequest, TextSetting
from analysis.storage import settings
from auth import ADMIN_ONLY

router = APIRouter(prefix="/chat")


@router.get("/prompt")
def get_prompt():
    return {"text": settings.load_chat_prompt(), "default": defaults.CHAT_PROMPT}


@router.put("/prompt", dependencies=ADMIN_ONLY)
def put_prompt(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_chat_prompt(body.text)
    return get_prompt()


@router.post("/index")
async def index(body: ChatIndexRequest):
    """Ein Dokument schrittweise einbetten: je Aufruf ein Paket, bis missing 0 ist."""
    return await run_llm(chat.index(dump(body.passages)))


@router.post("/search")
async def search(body: ChatRequest):
    """Absätze suchen, die zur Frage passen."""
    return await run_llm(chat.find_passages(body.name, body.question, dump(body.history), dump(body.passages),
                                            dump(body.parts), body.only))


@router.post("/answer")
async def answer(body: ChatRequest):
    """Frage aus den gefundenen Absätzen beantworten, jede Aussage mit Quellen."""
    return await run_llm(chat.answer(body.name, body.question, dump(body.history), dump(body.passages),
                                     settings.load_chat_prompt()))
