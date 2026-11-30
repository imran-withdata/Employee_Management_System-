from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models import Department, Employee
from app.security import hash_password
from app.schemas.employee import EmployeeCreate


class EmailAlreadyExists(Exception):
    pass


class DepartmentNotFound(Exception):
    pass


class ManagerNotFound(Exception):
    pass


def create_employee(db: Session, payload: EmployeeCreate) -> Employee:
    # It creates a new employee, saves them to the database, and returns the created employee.
    normalized_email = payload.email.strip().lower()

    existing_employee = (
        db.query(Employee).filter(Employee.email == normalized_email).first()
    )
    if existing_employee is not None:
        raise EmailAlreadyExists()

    if payload.department_id is not None:
        department = (
            db.query(Department)
            .filter(Department.id == payload.department_id)
            .first()
        )
        if department is None:
            raise DepartmentNotFound()

    if payload.manager_id is not None:
        manager = (
            db.query(Employee).filter(Employee.id == payload.manager_id).first()
        )
        if manager is None or not manager.is_active:
            raise ManagerNotFound()

    hashed_password = hash_password(payload.password)

    new_employee = Employee(
        full_name=payload.full_name,
        email=normalized_email,
        password_hash=hashed_password,
        role=payload.role,
        department_id=payload.department_id,
        manager_id=payload.manager_id,
    )

    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)
    return new_employee






def list_employees(db: Session,current_user: Employee,skip: int = 0,limit: int = 100,) -> list[Employee]:
    # Returns a list of employees based on their roles, with filtering and pagination applied at the query level.
    query = db.query(Employee)

    if current_user.role == "HR_ADMIN":
        pass
    elif current_user.role == "MANAGER":
        query = query.filter(
            or_(
                Employee.id == current_user.id,
                Employee.manager_id == current_user.id,
            )
        )
    else:
        query = query.filter(Employee.id == current_user.id)

    return (
        query.order_by(Employee.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )