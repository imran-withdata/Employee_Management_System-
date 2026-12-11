from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user, security
from app.models import Employee

from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    TokenResponse,
)
from app.schemas.employee import EmployeeResponse
from app.security import create_access_token

from app.services.auth_service import (
    InvalidRefreshToken,
    InvalidResetToken,
    authenticate_user,
    confirm_password_reset,
    issue_refresh_token,
    request_password_reset,
    revoke_refresh_token,
    revoke_token,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    employee = authenticate_user(db, email=payload.email, password=payload.password)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access_token = create_access_token(employee.id)
    refresh_token = issue_refresh_token(db, employee.id)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        employee, new_refresh_token = rotate_refresh_token(
            db,
            plain_token=payload.refresh_token,
        )
    except InvalidRefreshToken as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        ) from exc

    access_token = create_access_token(employee.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    payload: LogoutRequest | None = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_user: Employee = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    token = credentials.credentials
    token_payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    jti = token_payload["jti"]
    exp = token_payload["exp"]
    expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)

    revoke_token(db, jti=jti, expires_at=expires_at)

    if payload is not None and payload.refresh_token:
        revoke_refresh_token(db, plain_token=payload.refresh_token)

    return {"message": "Logged out"}


@router.get("/me", response_model=EmployeeResponse)
def read_current_user(current_user: Employee = Depends(get_current_user)) -> Employee:
    return current_user



# ..............POST /auth/password-reset/request....
@router.post("/password-reset/request", status_code=status.HTTP_200_OK)
def password_reset_request(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    request_password_reset(db, email=payload.email)
    return {"message": "If the account exists, a reset link has been sent"}

# ..............POST /auth/password-reset/confirm....
@router.post("/password-reset/confirm", status_code=status.HTTP_200_OK)
def password_reset_confirm(
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    try:
        confirm_password_reset(
            db,
            plain_token=payload.token,
            new_password=payload.new_password,
        )
    except InvalidResetToken as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token",
        ) from exc

    return {"message": "Password has been reset successfully"}