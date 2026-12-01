from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import create_access_token
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import authenticate_user, revoke_token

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

from datetime import datetime, timezone
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt
from sqlalchemy.orm import Session
from app.config import settings
from app.dependencies import get_current_user, security

from app.models import Employee
from app.schemas.employee import EmployeeResponse

@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    token = credentials.credentials
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    jti = payload["jti"]
    exp = payload["exp"]
    expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)

    revoke_token(db, jti=jti, expires_at=expires_at)
    return {"message": "Logged out"}

@router.get("/me", response_model=EmployeeResponse)
def read_current_user(current_user: Employee = Depends(get_current_user)) -> Employee:
    return current_user

"""
Verification
python -c "from app.routers.auth import router; print([route.path for route in router.routes])"
"""