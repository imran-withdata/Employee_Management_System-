from datetime import date

from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog  # আপনার প্রজেক্টের লগ মডেল পাথ
from app.models.employee import Employee, Role  # Role/Employee পাথ মিলিয়ে নিন
from app.schemas.digest import DigestPreviewItem
from app.utils.time import today_local  # আপনার প্রজেক্টের today_local পাথ


class FutureDate(Exception):
    """Raised when a requested digest date is in the future."""


def find_eligible_managers(db: Session) -> list[Employee]:
    # Query 1: সক্রিয় কর্মীদের মধ্যে যেসব manager_id আছে
    manager_ids_rows = (
        db.query(Employee.manager_id)
        .filter(
            Employee.is_active.is_(True),
            Employee.manager_id.isnot(None),
        )
        .distinct()
        .all()
    )
    manager_ids = [row[0] for row in manager_ids_rows]
    if not manager_ids:
        return []

    # Query 2: ওই id-গুলোর সক্রিয় MANAGER-রা
    return (
        db.query(Employee)
        .filter(
            Employee.id.in_(manager_ids),
            Employee.role == Role.MANAGER,
            Employee.is_active.is_(True),
        )
        .order_by(Employee.id.asc())
        .all()
    )


def build_digest(
    db: Session,
    manager: Employee,
    log_date: date,
) -> tuple[str, str, int, int]:
    # 1. Manager-এর সক্রিয় direct reports
    direct_reports = (
        db.query(Employee)
        .filter(
            Employee.manager_id == manager.id,
            Employee.is_active.is_(True),
        )
        .order_by(Employee.full_name.asc(), Employee.id.asc())
        .all()
    )
    report_ids = [emp.id for emp in direct_reports]

    # 2. একটি query দিয়ে ওই তারিখের log জমা দেওয়া employee_id-গুলো
    submitted_ids: set[int] = set()
    if report_ids:
        log_rows = (
            db.query(ActivityLog.employee_id)
            .filter(
                ActivityLog.employee_id.in_(report_ids),
                ActivityLog.log_date == log_date,
            )
            .distinct()
            .all()
        )
        submitted_ids = {row[0] for row in log_rows}

    # 3. দুই ভাগ: জমা দিয়েছে vs জমা দেয়নি
    submitted = [emp for emp in direct_reports if emp.id in submitted_ids]
    missing = [emp for emp in direct_reports if emp.id not in submitted_ids]

    # 4. Subject (কোনো নাম বা সংখ্যা নয়)
    subject = f"Daily team activity summary for {log_date.isoformat()}"

    # 5. Body (নিরপেক্ষ ভাষা)
    submitted_lines = (
        [f"- {emp.full_name}" for emp in submitted]
        if submitted
        else ["- None"]
    )
    missing_lines = (
        [f"- {emp.full_name}" for emp in missing]
        if missing
        else ["- None"]
    )

    body = "\n".join(
        [
            f"Date: {log_date.isoformat()}",
            "",
            f"Submitted ({len(submitted)}):",
            *submitted_lines,
            "",
            f"Not yet submitted ({len(missing)}):",
            *missing_lines,
        ]
    )

    return subject, body, len(submitted), len(missing)


def preview_digests(
    db: Session,
    log_date: date | None = None,
) -> list[DigestPreviewItem]:
    target_date = log_date if log_date is not None else today_local()
    if target_date > today_local():
        raise FutureDate(f"log_date {target_date.isoformat()} cannot be in the future.")

    managers = find_eligible_managers(db)
    previews: list[DigestPreviewItem] = []

    for manager in managers:
        subject, body, submitted_count, missing_count = build_digest(
            db=db,
            manager=manager,
            log_date=target_date,
        )
        previews.append(
            DigestPreviewItem(
                manager_id=manager.id,
                manager_name=manager.full_name,
                subject=subject,
                body=body,
                submitted_count=submitted_count,
                missing_count=missing_count,
            )
        )

    return previews