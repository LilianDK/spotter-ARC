"""Testnutzer und ihre Rechte."""
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException

from models import User, UserIn
from store import DEPARTMENTS, LOCK, USERS, new_id, require_unique_name

router = APIRouter(prefix="/api/users")
ADMIN = User(id="admin", name="Admin", right="admin")


# ---------- Rechte ----------
# ACHTUNG: Das ist noch keine Anmeldung. Der Browser nennt den gewählten Testnutzer selbst, damit sich die Rechte
# ausprobieren lassen. Vor dem echten Betrieb muss current_user durch eine richtige Anmeldung ersetzt werden.
def current_user(x_test_user: Annotated[str, Header()] = ADMIN.id) -> User:
    for user in list_users():
        if user.id == x_test_user:
            return user
    raise HTTPException(403, USERS.missing)


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser) -> None:
    if user.right != "admin":
        raise HTTPException(403, "Das darf nur der Admin.")


def require_field_creator(user: CurrentUser) -> None:
    if user.right not in ("admin", "anlegen"):
        raise HTTPException(403, "Dieser Nutzer darf Felder nur sehen.")


ADMIN_ONLY = [Depends(require_admin)]
FIELD_CREATORS = [Depends(require_field_creator)]


# ---------- Verwaltung ----------
@router.get("")
def list_users() -> list[User]:
    return [ADMIN, *USERS.load()]


def _check(data: UserIn, others: list[User]) -> None:
    require_unique_name(data.name, [ADMIN, *others])
    if data.department is not None and data.department not in {d.id for d in DEPARTMENTS.load()}:
        raise HTTPException(400, DEPARTMENTS.missing)


@router.post("", status_code=201, dependencies=ADMIN_ONLY)
def create_user(data: UserIn) -> User:
    with LOCK:
        users = USERS.load()
        _check(data, users)
        user = User(id=new_id(), **data.model_dump())
        USERS.save([*users, user])
        return user


@router.put("/{user_id}", dependencies=ADMIN_ONLY)
def update_user(user_id: str, data: UserIn) -> User:
    with LOCK:
        users = USERS.load()
        i = USERS.index(users, user_id)
        _check(data, users[:i] + users[i + 1:])
        users[i] = User(id=user_id, **data.model_dump())
        USERS.save(users)
        return users[i]


@router.delete("/{user_id}", status_code=204, dependencies=ADMIN_ONLY)
def delete_user(user_id: str) -> None:
    with LOCK:
        users = USERS.load()
        del users[USERS.index(users, user_id)]
        USERS.save(users)
