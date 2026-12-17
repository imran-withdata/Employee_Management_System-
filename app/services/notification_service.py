from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.notification import Notification


def create_notification(
    db: Session,
    employee_id: int,
    type: str,
    message: str,
) -> Notification:
    notification = Notification(
        employee_id=employee_id,
        type=type,
        message=message,
    )
    db.add(notification)
    return notification


def list_notifications(
    db: Session,
    current_user: Employee,
    skip: int = 0,
    limit: int = 20,
) -> list[Notification]:
    return (
        db.query(Notification)
        .filter(Notification.employee_id == current_user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )