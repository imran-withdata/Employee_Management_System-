from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_hr, get_current_user
from app.models import Employee
from app.schemas.department import DepartmentCreate, DepartmentResponse
from app.services.department_service import (
    DepartmentAlreadyExists,
    create_department,
    list_departments,
)

router = APIRouter(
    prefix="/departments",
    tags=["Departments"],
)

# .............. For GET /departments...........
@router.get("", response_model=list[DepartmentResponse])
def get_departments(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[DepartmentResponse]:
    return list_departments(db, skip=skip, limit=limit)

# .............. For post /departments...........
@router.post("",response_model=DepartmentResponse,status_code=status.HTTP_201_CREATED,)
def post_department(payload: DepartmentCreate,db: Session = Depends(get_db),current_hr: Employee = Depends(get_current_hr),) -> DepartmentResponse:
    try:
        return create_department(db, payload)
    except DepartmentAlreadyExists as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc) or "Department already exists",
        ) from exc