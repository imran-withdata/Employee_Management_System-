from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Employee
from app.schemas.activity_log import ActivityLogCreate, ActivityLogResponse
from app.services.activity_log_service import LogCutoffPassed, submit_log

router = APIRouter(
    prefix="/activity-logs",
    tags=["Activity logs"],
)

# .....................POST /activity-logs...................
@router.post(
    "",
    response_model=ActivityLogResponse,
    status_code=status.HTTP_200_OK,
)
def create_or_update_activity_log(
    payload: ActivityLogCreate,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> ActivityLogResponse:
    try:
        log = submit_log(
            db=db,
            current_user=current_user,
            payload=payload,
        )
    except LogCutoffPassed as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Daily log cutoff has passed",
        ) from exc

    return log




# .................GET /activity-logs/mine..........
from fastapi import  Query
from app.services.activity_log_service import (
    LogCutoffPassed,
    list_my_logs,
    submit_log,
)
@router.get("/mine",response_model=list[ActivityLogResponse],)
def get_my_activity_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[ActivityLogResponse]:
    return list_my_logs(
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
    )

# .......................GET /activity-logs/team...........
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Employee
from app.schemas.activity_log import (
    ActivityLogCreate,
    ActivityLogResponse,
    TeamLogItem,
)
from app.services.activity_log_service import (
    LogCutoffPassed,
    list_my_logs,
    list_team_logs,
    submit_log,
    get_log_for_user,
)

from app.services.organization_service import PermissionDenied


@router.get("/team",response_model=list[TeamLogItem],)

def get_team_activity_logs(
    log_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[TeamLogItem]:
    try:
        return list_team_logs(
            db=db,
            current_user=current_user,
            log_date=log_date,
            skip=skip,
            limit=limit,
        )
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc) or "Permission denied",
        ) from exc



# ..................GET /activity-logs/{log_id}............
@router.get("/{log_id}",response_model=ActivityLogResponse,)

def get_activity_log_by_id(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> ActivityLogResponse:
    log = get_log_for_user(
        db=db,
        current_user=current_user,
        log_id=log_id,
    )
    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity log not found",
        )

    return log

# ...........................PATCH /activity-logs/{id}/review.......

from app.schemas.activity_log import ActivityLogResponse, ReviewRequest
from app.services.activity_log_service import (
    ReviewPermissionDenied, 
    review_log,
)



@router.patch(
    "/{log_id}/review",
    response_model=ActivityLogResponse,
    status_code=status.HTTP_200_OK,
)
def review_activity_log(
    log_id: int,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    try:
        updated_log = review_log(
            db=db,
            actor=current_user,
            log_id=log_id,
            payload=payload,
        )
    except ReviewPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        ) from exc

    if updated_log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity log not found",
        )

    return updated_log


# ......................GET /activity-logs/completion..............

from app.schemas.activity_log import CompletionSummary
from app.services.activity_log_service import (
    FutureDate,
    PermissionDenied,
    get_completion,
)


@router.get(
    "/completion",
    response_model=CompletionSummary,
    status_code=status.HTTP_200_OK,
)
def get_activity_completion(
    log_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    try:
        return get_completion(
            db=db,
            current_user=current_user,
            log_date=log_date,
        )
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        ) from exc
    except FutureDate as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc) or "Future dates are not allowed",
        ) from exc