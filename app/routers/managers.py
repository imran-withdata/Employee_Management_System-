from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Employee
from app.schemas.employee import EmployeeResponse
from app.services.employee_service import PermissionDenied
from app.services.organization_service import list_direct_reports

router = APIRouter(
    prefix="/managers",
    tags=["Managers"],
)


@router.get("/{manager_id}/reports", response_model=list[EmployeeResponse])
def get_manager_reports(
    manager_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[EmployeeResponse]:
    try:
        reports = list_direct_reports(
            session=db,
            current_user=current_user,
            manager_id=manager_id,
            skip=skip,
            limit=limit,
        )
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc) or "Permission denied",
        ) from exc

    if reports is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manager not found",
        )

    return reports