from datetime import date, datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.activity_log import ActivityLog  # আপনার প্রজেক্টের লগ মডেল পাথ
from app.models.digest_job import DigestJob
from app.models.employee import Employee  # Role/Employee পাথ মিলিয়ে নিন
from app.schemas.digest import (
    DigestPreviewItem,
    DigestRunItem,
    DigestRunResponse,
)
from app.services.audit_service import log_event
from app.services.email_settings_service import get_settings as get_email_settings
from app.services.mail_sink import MailDeliveryError, send_email
from app.services.notification_service import create_notification  # আপনার পাথ অনুযায়ী

from zoneinfo import ZoneInfo
def today_local() -> date:
    tz_name = getattr(settings, "timezone", None) or "Asia/Dhaka"
    return datetime.now(ZoneInfo(tz_name)).date()


class FutureDate(Exception):
    """Raised when a requested digest date is in the future."""


class DigestsDisabled(Exception):
    """Raised when email digest delivery is disabled in email_settings."""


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
            Employee.role == "MANAGER",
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


def _get_or_create_job(db: Session, manager_id: int, log_date: date) -> DigestJob:
    job = (
        db.query(DigestJob)
        .filter(
            DigestJob.manager_id == manager_id,
            DigestJob.digest_date == log_date,
        )
        .first()
    )
    if job is not None:
        return job

    job = DigestJob(
        manager_id=manager_id,
        digest_date=log_date,
        status="pending",
        attempts=0,
    )
    db.add(job)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        job = (
            db.query(DigestJob)
            .filter(
                DigestJob.manager_id == manager_id,
                DigestJob.digest_date == log_date,
            )
            .first()
        )
        if job is None:
            raise
        return job

    db.refresh(job)
    return job


def run_digests(
    db: Session,
    actor: Employee,
    log_date: date | None = None,
) -> DigestRunResponse:
    target_date = log_date if log_date is not None else today_local()
    if target_date > today_local():
        raise FutureDate(f"log_date {target_date.isoformat()} cannot be in the future.")

    email_settings = get_email_settings(db)
    if not email_settings.enabled:
        raise DigestsDisabled("Email digest sending is disabled.")

    managers = find_eligible_managers(db)
    max_attempts = settings.digest_max_attempts

    counts = {
        "sent": 0,
        "failed": 0,
        "already_sent": 0,
        "in_progress": 0,
        "gave_up": 0,
    }
    items: list[DigestRunItem] = []

    for manager in managers:
        job = _get_or_create_job(db=db, manager_id=manager.id, log_date=target_date)

        if job.status == "sent":
            counts["already_sent"] += 1
            items.append(
                DigestRunItem(
                    manager_id=manager.id,
                    status="already_sent",
                    attempts=job.attempts,
                )
            )
            continue

        if job.status == "sending":
            counts["in_progress"] += 1
            items.append(
                DigestRunItem(
                    manager_id=manager.id,
                    status="in_progress",
                    attempts=job.attempts,
                )
            )
            continue

        if job.status == "failed" and job.attempts >= max_attempts:
            counts["gave_up"] += 1
            items.append(
                DigestRunItem(
                    manager_id=manager.id,
                    status="gave_up",
                    attempts=job.attempts,
                )
            )
            continue

        # দখল (atomic lock): শুধু pending বা failed থাকলে status -> sending এবং attempts + 1
        updated_rows = (
            db.query(DigestJob)
            .filter(
                DigestJob.id == job.id,
                DigestJob.status.in_(["pending", "failed"]),
            )
            .update(
                {
                    DigestJob.status: "sending",
                    DigestJob.attempts: DigestJob.attempts + 1,
                },
                synchronize_session=False,
            )
        )
        db.commit()

        if updated_rows != 1:
            db.refresh(job)
            counts["in_progress"] += 1
            items.append(
                DigestRunItem(
                    manager_id=manager.id,
                    status="in_progress",
                    attempts=job.attempts,
                )
            )
            continue

        db.refresh(job)
        subject, body, _, _ = build_digest(
            db=db,
            manager=manager,
            log_date=target_date,
        )

        try:
            send_email(
                to_email=manager.email,
                subject=subject,
                body=body,
                sender_name=email_settings.sender_name,
                sender_email=email_settings.sender_email,
                job_id=job.id,
            )
        except MailDeliveryError:
            job.status = "failed"
            job.last_error = "delivery failed"
            db.commit()
            db.refresh(job)
            counts["failed"] += 1
            items.append(
                DigestRunItem(
                    manager_id=manager.id,
                    status="failed",
                    attempts=job.attempts,
                )
            )
            continue

        job.status = "sent"
        job.sent_at = datetime.now(timezone.utc)
        job.last_error = None

        create_notification(
            db=db,
            recipient=manager,
            notification_type="digest",
            message=f"Team activity summary for {target_date.isoformat()} is available",
        )
        db.commit()
        db.refresh(job)

        counts["sent"] += 1
        items.append(
            DigestRunItem(
                manager_id=manager.id,
                status="sent",
                attempts=job.attempts,
            )
        )

    log_event(
        db=db,
        actor_id=actor.id,
        action="digest_run",
        target_id=None,
        details={
            "summary": (
                f"sent={counts['sent']} "
                f"failed={counts['failed']} "
                f"already_sent={counts['already_sent']} "
                f"in_progress={counts['in_progress']} "
                f"gave_up={counts['gave_up']}"
            )
        },
    )
    db.commit()

    return DigestRunResponse(
        log_date=target_date,
        total_managers=len(managers),
        sent=counts["sent"],
        failed=counts["failed"],
        already_sent=counts["already_sent"],
        in_progress=counts["in_progress"],
        gave_up=counts["gave_up"],
        items=items,
    )