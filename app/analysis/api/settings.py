"""Kriterien und RFx-Anatomie ansehen und ändern."""
from fastapi import APIRouter, HTTPException

from analysis import defaults
from analysis.api.common import dump
from analysis.models import Part, TextSetting
from analysis.storage import settings
from auth import ADMIN_ONLY

router = APIRouter()


@router.get("/criteria")
def get_criteria():
    return {"text": settings.load_criteria(), "default": defaults.CRITERIA}


@router.put("/criteria", dependencies=ADMIN_ONLY)
def put_criteria(body: TextSetting):
    """Leerer Text setzt auf den Standard zurück."""
    settings.save_criteria(body.text)
    return get_criteria()


@router.get("/anatomy")
def get_anatomy():
    return settings.load_anatomy()


@router.put("/anatomy", dependencies=ADMIN_ONLY)
def put_anatomy(parts: list[Part]):
    if not parts:
        raise HTTPException(400, "Mindestens ein Teil muss bleiben.")
    if len({p.name.casefold() for p in parts}) != len(parts) or len({p.id for p in parts}) != len(parts):
        raise HTTPException(400, "Die Namen der Teile müssen eindeutig sein.")
    settings.save_anatomy(dump(parts))
    return get_anatomy()


@router.delete("/anatomy", dependencies=ADMIN_ONLY)
def reset_anatomy():
    """Zurück zu den Standard-Teilen und -Prompts."""
    settings.reset_anatomy()
    return get_anatomy()
