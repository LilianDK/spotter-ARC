"""Testnutzer verwalten."""
from fastapi import APIRouter, HTTPException

from auth import ADMIN, ADMIN_ONLY, LoggedIn, end_sessions, hash_password
from models import StoredUser, User, UserIn
from store import DEPARTMENTS, LOCK, USERS, new_id, require_unique_name

router = APIRouter(prefix="/api/users")


@router.get("")
def list_users(user: LoggedIn) -> list[User]:
    """Der Admin sieht alle Nutzer, alle anderen nur sich selbst."""
    return [u.public() for u in ([ADMIN, *USERS.load()] if user.right == "admin" else [user])]


def _checked(user_id: str, data: UserIn, others: list[StoredUser], old_hash: str | None = None) -> StoredUser:
    require_unique_name(data.name, [ADMIN, *others])
    if data.department is not None and data.department not in {d.id for d in DEPARTMENTS.load()}:
        raise HTTPException(400, DEPARTMENTS.missing)
    password_hash = hash_password(data.password) if data.password else old_hash
    return StoredUser(id=user_id, password_hash=password_hash, **data.model_dump(exclude={"password"}))


@router.post("", status_code=201, dependencies=ADMIN_ONLY)
def create_user(data: UserIn) -> User:
    with LOCK:
        users = USERS.load()
        user = _checked(new_id(), data, users)
        USERS.save([*users, user])
        return user.public()


@router.put("/{user_id}", dependencies=ADMIN_ONLY)
def update_user(user_id: str, data: UserIn) -> User:
    """Ohne `password` bleibt das bisherige Passwort. Ein neues meldet den Nutzer überall ab."""
    with LOCK:
        users = USERS.load()
        i = USERS.index(users, user_id)
        users[i] = _checked(user_id, data, users[:i] + users[i + 1:], users[i].password_hash)
        USERS.save(users)
    if data.password:
        end_sessions(user_id)
    return users[i].public()


@router.delete("/{user_id}", status_code=204, dependencies=ADMIN_ONLY)
def delete_user(user_id: str) -> None:
    with LOCK:
        users = USERS.load()
        del users[USERS.index(users, user_id)]
        USERS.save(users)
    end_sessions(user_id)
