from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import settings
from app.models.activity_log import ActivityLog
from app.models.employee import Employee
from app.permissions import can_view_employee, can_view_log
from app.schemas.activity_log import (
    ActivityLogCreate,
    ActivityLogResponse,
    ReviewRequest,
    TeamLogItem,
)
from app.services.audit_service import log_event
from app.services.organization_service import PermissionDenied


class LogCutoffPassed(Exception):
    pass


class ReviewPermissionDenied(Exception):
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
def list_team_logs(
    db: Session,
    current_user: Employee,
    log_date: date | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[TeamLogItem]:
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
def get_log_for_user(
    db: Session,
    current_user: Employee,
    log_id: int,
) -> ActivityLog | None:
    log = db.query(ActivityLog).filter(ActivityLog.id == log_id).first()
    if log is None:
        return None

    owner = db.query(Employee).filter(Employee.id == log.employee_id).first()

    if not can_view_log(current_user=current_user, log=log, owner=owner):
        return None

    return log


# .....................GET /employees/{id}/activity......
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


# .........................PATCH /activity-logs/{id}/review.......
from app.services.notification_service import create_notification # ADD GET /notifications in review_log
def review_log(
    db: Session,
    actor: Employee,
    log_id: int,
    payload: ReviewRequest,
) -> ActivityLog | None:
    if actor.role != "MANAGER":
        raise ReviewPermissionDenied("Only managers can review activity logs")

    activity_log = (
        db.query(ActivityLog)
        .filter(ActivityLog.id == log_id)
        .first()
    )
    if activity_log is None:
        return None

    owner = (
        db.query(Employee)
        .filter(Employee.id == activity_log.employee_id)
        .first()
    )
    if owner is None:
        return None

    if owner.manager_id != actor.id:
        return None

    now_utc = datetime.now(timezone.utc)
    activity_log.review_status = payload.review_status
    activity_log.review_comment = payload.comment
    activity_log.reviewed_by = actor.id
    activity_log.reviewed_at = now_utc

    log_event(
        db=db,
        actor_id=actor.id,
        action="log_reviewed",
        target_id=activity_log.id,
        details=f"status={payload.review_status}",
    )
# ................Add GET /notifications {review_log}
    if payload.review_status == "follow_up_needed":
        review_message = f"Follow-up needed on your activity log for {activity_log.log_date}."
    else:
        review_message = f"Your activity log for {activity_log.log_date} has been reviewed."

    create_notification(
        db=db,
        employee_id=activity_log.employee_id,
        type="log_reviewed",
        message=review_message,
    )

    db.commit()
    db.refresh(activity_log)
    return activity_log





# ......................GET /activity-logs/completion..............
from app.models.department import Department 
from app.schemas.activity_log import CompletionSummary, DepartmentCompletion


class FutureDate(Exception):
    pass


def today_local() -> date:
    tz_name = getattr(settings, "APP_TIMEZONE", None) or getattr(settings, "app_timezone", "Asia/Dhaka")
    return datetime.now(ZoneInfo(tz_name)).date()


def get_completion(
    db: Session,
    current_user: Employee,
    log_date: date | None = None,
) -> CompletionSummary:
    if current_user.role == "EMPLOYEE":
        raise PermissionDenied("Employees are not allowed to view activity completion")

    today = today_local()
    target_date = log_date if log_date is not None else today

    if target_date > today:
        raise FutureDate("Cannot calculate completion for a future date")

    emp_query = db.query(Employee).filter(Employee.is_active.is_(True))
    if current_user.role == "HR_ADMIN":
        pass
    elif current_user.role == "MANAGER":
        emp_query = emp_query.filter(Employee.manager_id == current_user.id)
    else:
        raise PermissionDenied("Insufficient permissions to view activity completion")

    employees = emp_query.order_by(Employee.id.asc()).all()

    if not employees:
        return CompletionSummary(
            log_date=target_date,
            total=0,
            submitted=0,
            missing=0,
            completion_percent=0.0,
            by_department=[],
        )

    employee_ids = [emp.id for emp in employees]

    submitted_rows = (
        db.query(ActivityLog.employee_id)
        .filter(
            ActivityLog.employee_id.in_(employee_ids),
            ActivityLog.log_date == target_date,
        )
        .distinct()
        .all()
    )
    submitted_ids: set[int] = {row[0] for row in submitted_rows}

    departments = db.query(Department).all()
    dept_name_by_id: dict[int, str] = {dept.id: dept.name for dept in departments}

    grouped_counts: dict[int | None, dict[str, int]] = {}
    for emp in employees:
        dept_key = emp.department_id
        if dept_key not in grouped_counts:
            grouped_counts[dept_key] = {"total": 0, "submitted": 0}
        grouped_counts[dept_key]["total"] += 1
        if emp.id in submitted_ids:
            grouped_counts[dept_key]["submitted"] += 1

    by_department: list[DepartmentCompletion] = []
    overall_total = 0
    overall_submitted = 0

    for dept_key, counts in grouped_counts.items():
        emp_total = counts["total"]
        emp_submitted = counts["submitted"]
        emp_missing = emp_total - emp_submitted
        emp_percent = (
            round((emp_submitted / emp_total) * 100, 1) if emp_total > 0 else 0.0
        )

        overall_total += emp_total
        overall_submitted += emp_submitted

        dept_name = (
            dept_name_by_id.get(dept_key)
            if dept_key is not None
            else None
        )

        by_department.append(
            DepartmentCompletion(
                department_id=dept_key,
                department_name=dept_name,
                total=emp_total,
                submitted=emp_submitted,
                missing=emp_missing,
                completion_percent=emp_percent,
            )
        )

    overall_missing = overall_total - overall_submitted
    overall_percent = (
        round((overall_submitted / overall_total) * 100, 1)
        if overall_total > 0
        else 0.0
    )

    return CompletionSummary(
        log_date=target_date,
        total=overall_total,
        submitted=overall_submitted,
        missing=overall_missing,
        completion_percent=overall_percent,
        by_department=by_department,
    )