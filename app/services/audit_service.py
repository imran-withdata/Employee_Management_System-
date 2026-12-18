from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent


def log_event(
    db: Session,
    actor_id: int | None,
    action: str,
    target_id: int | None = None,
    details: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        target_id=target_id,
        details=details,
    )
    db.add(event)
    return event

# ............................GET /admin/audit-events............
from datetime import date
from app.models.audit_event import AuditEvent
from sqlalchemy import desc, func

def list_audit_events(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    action: str | None = None,
    actor_id: int | None = None,
    target_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[AuditEvent]:
    query = db.query(AuditEvent)

    if action is not None:
        query = query.filter(AuditEvent.action == action)

    if actor_id is not None:
        query = query.filter(AuditEvent.actor_id == actor_id)

    if target_id is not None:
        query = query.filter(AuditEvent.target_id == target_id)

    if date_from is not None:
        query = query.filter(func.date(AuditEvent.created_at) >= date_from)

    if date_to is not None:
        query = query.filter(func.date(AuditEvent.created_at) <= date_to)

    return (
        query.order_by(desc(AuditEvent.created_at), desc(AuditEvent.id))
        .offset(skip)
        .limit(limit)
        .all()
    )