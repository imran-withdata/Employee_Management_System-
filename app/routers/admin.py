from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_hr
from app.models.employee import Employee
from app.schemas.audit import AuditEventResponse
from app.services.audit_service import list_audit_events

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


@router.get(
    "/audit-events",
    response_model=list[AuditEventResponse],
    status_code=status.HTTP_200_OK,
)
def get_audit_events(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    action: str | None = Query(default=None, max_length=50),
    actor_id: int | None = Query(default=None),
    target_id: int | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_hr),
):
    return list_audit_events(
        db=db,
        skip=skip,
        limit=limit,
        action=action,
        actor_id=actor_id,
        target_id=target_id,
        date_from=date_from,
        date_to=date_to,
    )