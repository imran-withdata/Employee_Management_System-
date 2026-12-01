from sqlalchemy.orm import Session

from app.models import Department
from app.schemas.department import DepartmentCreate


class DepartmentAlreadyExists(Exception):
    pass


def list_departments(
    session: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[Department]:
    return (
        session.query(Department)
        .order_by(Department.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_department(
    session: Session,
    payload: DepartmentCreate,
) -> Department:
    cleaned_name = payload.name.strip()

    existing = (
        session.query(Department)
        .filter(Department.name == cleaned_name)
        .first()
    )
    if existing is not None:
        raise DepartmentAlreadyExists(f"Department '{cleaned_name}' already exists")

    department = Department(name=cleaned_name)
    session.add(department)
    session.commit()
    session.refresh(department)
    return department