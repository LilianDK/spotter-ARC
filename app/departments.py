"""Die zwei Abteilungen und ihre Klarnamen."""
from fastapi import APIRouter

from models import Department, DepartmentIn
from store import DEPARTMENTS, LOCK, require_unique_name
from users import ADMIN_ONLY

router = APIRouter(prefix="/api/departments")


@router.get("")
def list_departments() -> list[Department]:
    return DEPARTMENTS.load()


@router.put("/{department_id}", dependencies=ADMIN_ONLY)
def rename_department(department_id: str, data: DepartmentIn) -> Department:
    with LOCK:
        departments = DEPARTMENTS.load()
        i = DEPARTMENTS.index(departments, department_id)
        require_unique_name(data.name, departments[:i] + departments[i + 1:])
        departments[i] = Department(id=department_id, name=data.name)
        DEPARTMENTS.save(departments)
        return departments[i]
