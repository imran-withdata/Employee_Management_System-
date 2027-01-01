from datetime import date

from fastapi import APIRouter, Depends, Query, status, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_hr, get_db
from app.schemas.email_settings import EmailSettingsResponse, EmailSettingsUpdate
from app.models.employee import Employee
from app.schemas.audit import AuditEventResponse
from app.services.audit_service import list_audit_events

from app.services.email_settings_service import (
    InvalidSettings,
    get_settings,
    update_settings,
)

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



# ..................GET /admin/email-settings..........
@router.get("/email-settings", response_model=EmailSettingsResponse)
def read_email_settings(
    db: Session = Depends(get_db),
    current_hr: Employee = Depends(get_current_hr),
):
    return get_settings(db)

# ....................PATCH /admin/email-settings.........
@router.patch("/email-settings", response_model=EmailSettingsResponse)
def patch_email_settings(
    payload: EmailSettingsUpdate,
    db: Session = Depends(get_db),
    current_hr: Employee = Depends(get_current_hr),
):
    try:
        return update_settings(db=db, actor=current_hr, payload=payload)
    except InvalidSettings as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid email settings",
        ) from exc




# .........................POST /api/v1/admin/digests/preview.........
from app.schemas.digest import DigestPreviewItem, DigestRequest
from app.services.digest_service import FutureDate, preview_digests


@router.post("/digests/preview", response_model=list[DigestPreviewItem])
def preview_admin_digests(
    payload: DigestRequest | None = None,
    db: Session = Depends(get_db),
    current_hr: Employee = Depends(get_current_hr),
):
    target_date = payload.log_date if payload is not None else None
    try:
        return preview_digests(db=db, log_date=target_date)
    except FutureDate as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="log_date cannot be in the future",
        ) from exc


# ......................POST /admin/digests/run.............
from app.schemas.digest import DigestRunResponse
from app.services.digest_service import DigestsDisabled, run_digests


@router.post("/digests/run", response_model=DigestRunResponse)
def run_admin_digests(
    payload: DigestRequest | None = None,
    db: Session = Depends(get_db),
    current_hr: Employee = Depends(get_current_hr),
):
    target_date = payload.log_date if payload is not None else None
    try:
        return run_digests(db=db, actor=current_hr, log_date=target_date)
    except FutureDate as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="log_date cannot be in the future",
        ) from exc
    except DigestsDisabled as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email digests are disabled",
        ) from exc