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



# ...................For GET /employees/{id}..........
from app.models import Employee
from app.permissions import can_view_employee

def get_employee_for_user(
    db: Session,
    current_user: Employee,
    employee_id: int,
) -> Employee | None:
#    Searches for an employee by `employee_id` and returns the employee if `can_view_employee` is true.
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if employee is None:
        return None

    if not can_view_employee(current_user, employee):
        return None

    return employee



# ......................For PATCH /employees/{id}..........

from app.schemas.employee import EmployeeUpdate


class PermissionDenied(Exception):
    pass


def update_employee(
    db: Session,
    current_user: Employee,
    employee_id: int,
    payload: EmployeeUpdate,
) -> Employee | None:
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if employee is None:
        return None

    if current_user.role != "HR_ADMIN" and employee.id != current_user.id:
        return None

    updates = payload.model_dump(exclude_unset=True)

    if current_user.role != "HR_ADMIN":
        disallowed_fields = set(updates.keys()) - {"full_name"}
        if disallowed_fields:
            raise PermissionDenied("Not enough permissions to update these fields")

    if "email" in updates and updates["email"] is not None:
        normalized_email = updates["email"].strip().lower()
        existing_user = (
            db.query(Employee)
            .filter(
                Employee.email == normalized_email,
                Employee.id != employee.id,
            )
            .first()
        )
        if existing_user is not None:
            raise EmailAlreadyExists("Email already registered")
        updates["email"] = normalized_email

    if "department_id" in updates and updates["department_id"] is not None:
        department = (
            db.query(Department)
            .filter(Department.id == updates["department_id"])
            .first()
        )
        if department is None:
            raise DepartmentNotFound("Department not found")

    for field, value in updates.items():
        setattr(employee, field, value)

    db.commit()
    db.refresh(employee)
    return employee


#  ....................For PATCH /employees/{id}/manager...............
from sqlalchemy.orm import Session

from app.models import Employee
from app.services.audit_service import log_event



from app.services.notification_service import create_notification # ADD GET /notifications in change manager function

class InvalidManagerAssignment(Exception):
    pass


class ManagerNotFound(Exception):
    pass


def change_manager(
    db: Session,
    actor: Employee,
    employee_id: int,
    new_manager_id: int,
) -> Employee | None:
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )
    if employee is None:
        return None

    if new_manager_id == employee.id:
        raise InvalidManagerAssignment("An employee cannot be their own manager")

    new_manager = (
        db.query(Employee)
        .filter(
            Employee.id == new_manager_id,
            Employee.is_active.is_(True),
        )
        .first()
    )
    if new_manager is None:
        raise ManagerNotFound(f"Active manager with id {new_manager_id} not found")

    if new_manager.role not in {"MANAGER", "HR_ADMIN"}:
        raise InvalidManagerAssignment(
            "Only users with MANAGER or HR_ADMIN role can be assigned as a manager"
        )

    current_manager = new_manager
    steps = 0
    max_steps = 100

    while current_manager is not None:
        if current_manager.id == employee.id:
            raise InvalidManagerAssignment(
                "Assigning this manager would create a reporting cycle"
            )

        steps += 1
        if steps >= max_steps:
            raise InvalidManagerAssignment(
                "Reporting chain exceeded maximum depth while checking for cycles"
            )

        if current_manager.manager_id is None:
            break

        current_manager = (
            db.query(Employee)
            .filter(Employee.id == current_manager.manager_id)
            .first()
        )

    old_manager_id = employee.manager_id
    employee.manager_id = new_manager.id

    log_event(
        db=db,
        actor_id=actor.id,
        action="manager_changed",
        target_id=employee.id,
        details=f"from {old_manager_id} to {new_manager.id}",
    )

# ................add notification.............{GET /notifications}
    create_notification(
        db=db,
        employee_id=employee.id,
        type="manager_changed",
        message=f"Your reporting manager has been updated to {new_manager.full_name}.",
    )

    create_notification(
        db=db,
        employee_id=new_manager.id,
        type="manager_changed",
        message=f"{employee.full_name} has been assigned to you as a direct report.",
    )

    db.commit()
    db.refresh(employee)
    return employee

# .................POST /employees/{id}/deactivate.......
from datetime import datetime, timezone
from app.models.refresh_token import RefreshToken

class CannotDeactivateSelf(Exception):
    pass


class HasActiveReports(Exception):
    pass


def deactivate_employee(
    db: Session,
    actor: Employee,
    employee_id: int,
) -> Employee | None:
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )
    if employee is None:
        return None

    if employee.id == actor.id:
        raise CannotDeactivateSelf("Cannot deactivate own account")

    if not employee.is_active:
        return employee

    has_active_reports = (
        db.query(Employee)
        .filter(
            Employee.manager_id == employee.id,
            Employee.is_active.is_(True),
        )
        .first()
        is not None
    )
    if has_active_reports:
        raise HasActiveReports("Employee has active direct reports")

    now_utc = datetime.now(timezone.utc)
    employee.is_active = False

    active_refresh_tokens = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.employee_id == employee.id,
            RefreshToken.revoked_at.is_(None),
        )
        .all()
    )
    for token_row in active_refresh_tokens:
        token_row.revoked_at = now_utc

    log_event(
        db=db,
        actor_id=actor.id,
        action="employee_deactivated",
        target_id=employee.id,
        details="deactivated by HR",
    )

    db.commit()
    db.refresh(employee)
    return employee
