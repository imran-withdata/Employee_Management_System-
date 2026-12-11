from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import settings
from app.models.activity_log import ActivityLog
from app.models.employee import Employee
from app.schemas.activity_log import ActivityLogCreate


class LogCutoffPassed(Exception):
    pass

# ...........For Activity log ..................
def submit_log(
    db: Session,
    current_user: Employee,
    payload: ActivityLogCreate,
) -> ActivityLog:
    tz = ZoneInfo(settings.APP_TIMEZONE)
    now_local = datetime.now(tz)

    if now_local.hour >= settings.ACTIVITY_LOG_CUTOFF_HOUR:
        raise LogCutoffPassed(
            f"Activity logs cannot be submitted or updated after {settings.activity_log_cutoff_hour}:00 ({settings.app_timezone})"
        )

    today_local = now_local.date()

    existing_log = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id == current_user.id,
            ActivityLog.log_date == today_local,
        )
        .first()
    )

    if existing_log is not None:
        existing_log.content = payload.content
        target_log = existing_log
    else:
        new_log = ActivityLog(
            employee_id=current_user.id,
            log_date=today_local,
            content=payload.content,
        )
        db.add(new_log)
        target_log = new_log

    db.commit()
    db.refresh(target_log)
    return target_log

# .....................GET /activity-logs/mine..........

def list_my_logs(
    db: Session,
    current_user: Employee,
    skip: int = 0,
    limit: int = 20,
) -> list[ActivityLog]:
    return (
        db.query(ActivityLog)
        .filter(ActivityLog.employee_id == current_user.id)
        .order_by(ActivityLog.log_date.desc(), ActivityLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# .......................GET /activity-logs/team...........

from datetime import date, datetime
from zoneinfo import ZoneInfo

# from sqlalchemy.orm import Session

from app.config import settings
from app.models.activity_log import ActivityLog
from app.models.employee import Employee
from app.schemas.activity_log import ActivityLogCreate, ActivityLogResponse, TeamLogItem
from app.services.organization_service import PermissionDenied


def list_team_logs(db: Session,current_user: Employee,log_date: date | None = None,skip: int = 0,limit: int = 20,) -> list[TeamLogItem]:
    if current_user.role == "EMPLOYEE":
        raise PermissionDenied("Employees are not allowed to view team activity logs")

    target_date = (
        log_date
        if log_date is not None
        else datetime.now(ZoneInfo(settings.app_timezone)).date()
    )

    emp_query = db.query(Employee).filter(Employee.is_active.is_(True))
    if current_user.role == "MANAGER":
        emp_query = emp_query.filter(Employee.manager_id == current_user.id)
    elif current_user.role != "HR_ADMIN":
        raise PermissionDenied("Insufficient permissions to view team activity logs")

    employees = (
        emp_query.order_by(Employee.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    if not employees:
        return []

    employee_ids = [emp.id for emp in employees]

    logs = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.employee_id.in_(employee_ids),
            ActivityLog.log_date == target_date,
        )
        .all()
    )

    logs_by_employee: dict[int, ActivityLog] = {
        entry.employee_id: entry for entry in logs
    }

    result: list[TeamLogItem] = []
    for emp in employees:
        matched_log = logs_by_employee.get(emp.id)
        if matched_log is not None:
            result.append(
                TeamLogItem(
                    employee_id=emp.id,
                    full_name=emp.full_name,
                    log_date=target_date,
                    status="submitted",
                    log=ActivityLogResponse.model_validate(matched_log),
                )
            )
        else:
            result.append(
                TeamLogItem(
                    employee_id=emp.id,
                    full_name=emp.full_name,
                    log_date=target_date,
                    status="missing",
                    log=None,
                )
            )

    return result


# ..................GET /activity-logs/{log_id}............
from app.permissions import can_view_log


def get_log_for_user(db: Session,current_user: Employee,log_id: int,) -> ActivityLog | None:
    log = db.query(ActivityLog).filter(ActivityLog.id == log_id).first()
    if log is None:
        return None

    owner = db.query(Employee).filter(Employee.id == log.employee_id).first()

    if not can_view_log(current_user=current_user, log=log, owner=owner):
        return None

    return log


# .....................GET /employees/{id}/activity......
# from sqlalchemy.orm import Session

from app.models import Employee
from app.models.activity_log import ActivityLog 
from app.permissions import can_view_employee

def list_employee_logs(
    db: Session,
    current_user: Employee,
    employee_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[ActivityLog] | None:
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )
    if employee is None:
        return None

    if not can_view_employee(current_user, employee):
        return None

    return (
        db.query(ActivityLog)
        .filter(ActivityLog.employee_id == employee.id)
        .order_by(ActivityLog.log_date.desc(), ActivityLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )