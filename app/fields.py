"""Eigene Felder, die der Admin für die Ausschreibungen anlegt."""
import math
from datetime import date

from fastapi import APIRouter, HTTPException

from models import CustomField, CustomFieldIn, FieldChange
from store import FIELDS, LOCK, TENDERS, new_id, require_unique_name
from users import ADMIN_ONLY, FIELD_CREATORS

router = APIRouter(prefix="/api/fields")


@router.get("")
def list_fields() -> list[CustomField]:
    return FIELDS.load()


@router.post("", status_code=201, dependencies=FIELD_CREATORS)
def create_field(data: CustomFieldIn) -> CustomField:
    with LOCK:
        fields = FIELDS.load()
        require_unique_name(data.name, fields)
        field = CustomField(id=new_id(), **data.model_dump())
        FIELDS.save([*fields, field])
        return field


@router.put("/{field_id}", dependencies=ADMIN_ONLY)
def update_field(field_id: str, data: FieldChange) -> CustomField:
    with LOCK:
        fields = FIELDS.load()
        i = FIELDS.index(fields, field_id)
        require_unique_name(data.name, fields[:i] + fields[i + 1:])
        if fields[i].type == "select" and not data.options:
            raise HTTPException(400, "Eine Auswahl braucht mindestens eine Option.")
        fields[i] = fields[i].model_copy(update=data.model_dump())
        FIELDS.save(fields)
        return fields[i]


@router.delete("/{field_id}", status_code=204, dependencies=ADMIN_ONLY)
def delete_field(field_id: str) -> None:
    """Feld samt seinen Werten in allen Ausschreibungen löschen."""
    with LOCK:
        fields = FIELDS.load()
        del fields[FIELDS.index(fields, field_id)]
        tenders = TENDERS.load()
        if any(field_id in t.custom for t in tenders):
            for tender in tenders:
                tender.custom.pop(field_id, None)
            TENDERS.save(tenders)
        FIELDS.save(fields)


def checked_values(values: dict, old: dict) -> dict:
    """Werte der eigenen Felder gegen die Felddefinition prüfen. Unveränderte Werte bleiben immer gültig."""
    result = {}
    for field in FIELDS.load():
        value = values.get(field.id)
        if value is None or value == "":
            continue
        if value != old.get(field.id) and not _fits(field, value):
            raise HTTPException(400, f"Der Wert für „{field.name}“ passt nicht zum Feldtyp.")
        result[field.id] = value
    return result


def _fits(field: CustomField, value) -> bool:
    match field.type:
        case "boolean":
            return isinstance(value, bool)
        case "number":
            return isinstance(value, float) and math.isfinite(value)
        case "select":
            return value in field.options
        case "date":
            return isinstance(value, str) and _is_iso_date(value)
        case _:
            return isinstance(value, str) and len(value) <= 2000


def _is_iso_date(value: str) -> bool:
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False
