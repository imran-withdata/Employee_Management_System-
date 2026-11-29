from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import create_access_token
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/login", response_model=TokenResponse )
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    employee = authenticate_user(db,email = payload.email, password=payload.password)

    if employee is None :
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail= "Invalid email or passeord",
        )

    access_token = create_access_token(employee.id)
    return TokenResponse(access_token=access_token)


from app.dependencies import get_current_user
from app.models import Employee
from app.schemas.employee import EmployeeResponse

@router.get("/me", response_model=EmployeeResponse)
def read_current_user(current_user: Employee = Depends(get_current_user)) -> Employee:
    return current_user

"""
Verification
python -c "from app.routers.auth import router; print([route.path for route in router.routes])"
"""