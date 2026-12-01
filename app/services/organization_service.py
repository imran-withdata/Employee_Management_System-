from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Employee


def build_org_tree(
    session: Session,
    current_user: Employee,
) -> list[dict]:
    if current_user.role == "HR_ADMIN":
        employees = (
            session.query(Employee)
            .filter(Employee.is_active.is_(True))
            .all()
        )
    elif current_user.role == "MANAGER":
        employees = (
            session.query(Employee)
            .filter(
                Employee.is_active.is_(True),
                or_(
                    Employee.id == current_user.id,
                    Employee.manager_id == current_user.id,
                ),
            )
            .all()
        )
    else:
        if current_user.manager_id is not None:
            employees = (
                session.query(Employee)
                .filter(
                    Employee.is_active.is_(True),
                    or_(
                        Employee.id == current_user.id,
                        Employee.id == current_user.manager_id,
                    ),
                )
                .all()
            )
        else:
            employees = (
                session.query(Employee)
                .filter(
                    Employee.is_active.is_(True),
                    Employee.id == current_user.id,
                )
                .all()
            )

    nodes_by_id: dict[int, dict] = {}
    for emp in employees:
        nodes_by_id[emp.id] = {
            "id": emp.id,
            "full_name": emp.full_name,
            "role": emp.role,
            "department_id": emp.department_id,
            "children": [],
        }

    roots: list[dict] = []
    for emp in employees:
        node = nodes_by_id[emp.id]
        if emp.manager_id is not None and emp.manager_id in nodes_by_id:
            nodes_by_id[emp.manager_id]["children"].append(node)
        else:
            roots.append(node)

    return roots



# ...............For GET /managers/{id}/reports...........

from sqlalchemy.orm import Session

from app.models import Employee
from app.schemas.employee import EmployeeResponse
from app.services.employee_service import PermissionDenied


def list_direct_reports(
    session: Session,
    current_user: Employee,
    manager_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[EmployeeResponse] | None:
    if current_user.role == "EMPLOYEE":
        raise PermissionDenied("Employees are not allowed to view direct reports")

    if current_user.role != "HR_ADMIN" and manager_id != current_user.id:
        return None

    manager = (
        session.query(Employee)
        .filter(Employee.id == manager_id)
        .first()
    )
    if manager is None:
        return None

    reports = (
        session.query(Employee)
        .filter(
            Employee.manager_id == manager_id,
            Employee.is_active.is_(True),
        )
        .order_by(Employee.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return reports