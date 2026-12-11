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


# ...........................For GET /employees/{id}...........

from app.dependencies import get_current_user
from app.schemas.employee import EmployeeResponse
from app.services.employee_service import get_employee_for_user, list_employees


@router.get("/{employee_id}", response_model=EmployeeResponse)
def read_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> Employee:
    employee = get_employee_for_user(db, current_user, employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )
    return employee



# ......................For PATCH /employees/{id}..........Update data Indivesually
from app.schemas.employee import EmployeeResponse, EmployeeUpdate
from app.services.employee_service import (
    DepartmentNotFound,
    EmailAlreadyExists,
    PermissionDenied,
    update_employee,
)

@router.put("/{employee_id}", response_model=EmployeeResponse)
def patch_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> Employee:
    try:
        employee = update_employee(db, current_user, employee_id, payload)
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc) or "Not enough permissions",
        )
    except EmailAlreadyExists as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc) or "Email already registered",
        )
    except DepartmentNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc) or "Department not found",
        )

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    return employee





#  ....................For PATCH /employees/{id}/manager...............
from app.schemas.employee import EmployeeResponse, ManagerAssign
from app.services.employee_service import (
    InvalidManagerAssignment,
    ManagerNotFound,
    change_manager,
)


@router.patch("/{employee_id}/manager",response_model=EmployeeResponse,)
def patch_employee_manager(employee_id: int,payload: ManagerAssign,db: Session = Depends(get_db),current_hr: Employee = Depends(get_current_hr),) -> EmployeeResponse:
    try:
        updated_employee = change_manager(
            db=db,
            actor=current_hr,
            employee_id=employee_id,
            new_manager_id=payload.manager_id,
        )
    except ManagerNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc) or "Manager not found",
        ) from exc
    except InvalidManagerAssignment as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc) or "Invalid manager assignment",
        ) from exc

    if updated_employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    return updated_employee

# ..................POST "/{employee_id}/deactivate".......

from app.services.employee_service import (
    CannotDeactivateSelf,
    HasActiveReports,
    deactivate_employee,
)

@router.post(
    "/{employee_id}/deactivate",
    response_model=EmployeeResponse,
    status_code=status.HTTP_200_OK,
)
def deactivate_employee_endpoint(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_hr),
) -> Employee:
    try:
        employee = deactivate_employee(
            db=db,
            actor=current_user,
            employee_id=employee_id,
        )
    except CannotDeactivateSelf as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Cannot deactivate your own account",
        ) from exc
    except HasActiveReports as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot deactivate employee with active direct reports",
        ) from exc

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    return employee

# ........................GET /employees/{id}/activity.............

# from fastapi import APIRouter, Depends, HTTPException, Query, status
# from sqlalchemy.orm import Session
# from app.database import get_db
# from app.dependencies import get_current_user  
# from app.models import Employee
from app.schemas.activity_log import ActivityLogResponse  
from app.services.activity_log_service import list_employee_logs


@router.get(
    "/{employee_id}/activity",
    response_model=list[ActivityLogResponse],
    status_code=status.HTTP_200_OK,
)
def get_employee_activity_logs(
    employee_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
):
    logs = list_employee_logs(
        db=db,
        current_user=current_user,
        employee_id=employee_id,
        skip=skip,
        limit=limit,
    )
    if logs is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )
    return logs
