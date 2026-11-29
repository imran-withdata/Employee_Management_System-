from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_hr, get_current_user
from app.models import Employee
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.services.employee_service import (
    DepartmentNotFound,
    EmailAlreadyExists,
    ManagerNotFound,
    create_employee,
    list_employees,
)

router = APIRouter(prefix="/employees", tags= ["Employees"])

@router.post("",response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED,)
def create_new_employee(payload: EmployeeCreate,db: Session= Depends(get_db),current_hr= Depends(get_current_hr),) -> EmployeeResponse:
    try: 
        return create_employee(db, payload)
    except EmailAlreadyExists:
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail= "Email alraedy exists",
        )
    except DepartmentNotFound:
        raise HTTPException(
            status_code= status.HTTP_404_NOT_FOUND,
            detail= "Depatment not found",
        )
    except ManagerNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manager not found",
        )




@router.get("", response_model= list[EmployeeResponse])
def get_employees(
    skip: int= Query(default=0, ge=0),
    limit: int=Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[Employee]:
    return list_employees(db, current_user, skip=skip, limit=limit)

