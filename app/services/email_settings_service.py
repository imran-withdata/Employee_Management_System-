from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.orm import Session

from app.config import settings 
from app.models.email_settings import EmailSettings
from app.models.employee import Employee
from app.schemas.email_settings import EmailSettingsUpdate
from app.services.audit_service import log_event

class InvalidSettings(Exception):
    """Raised when email digest settings fail domain or timezone validation."""


def get_settings(db: Session) -> EmailSettings:
    record = db.query(EmailSettings).filter(EmailSettings.id == 1).first()
    if record is not None:
        return record

    record = EmailSettings(
        id=1,
        digest_hour=17,
        digest_minute=30,
        timezone=settings.app_timezone,
        sender_name="EMS Digest",
        sender_email="no-reply@example.com",
        enabled=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record



def update_settings(
    db: Session,
    actor: Employee,
    payload: EmailSettingsUpdate,
) -> EmailSettings:
    record = get_settings(db)

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise InvalidSettings("No settings fields provided to update.")

    for field, value in updates.items():
        if value is None:
            raise InvalidSettings(f"Field '{field}' cannot be null.")

    if "timezone" in updates:
        tz_name = updates["timezone"]
        try:
            ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise InvalidSettings(f"Invalid timezone: '{tz_name}'.") from exc

    changes: dict[str, dict[str, object]] = {}
    for field, new_value in updates.items():
        old_value = getattr(record, field)
        if old_value != new_value:
            changes[field] = {"old": old_value, "new": new_value}

    if not changes:
        return record

    for field, diff in changes.items():
        setattr(record, field, diff["new"])
    record.updated_by = actor.id

    log_event(
        db=db,
        actor_id=actor.id,
        action="email_settings_updated",
        target_id=None,
        details={"changes": changes},
    )

    db.commit()
    db.refresh(record)
    return record