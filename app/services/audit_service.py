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