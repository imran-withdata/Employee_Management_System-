from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Employee
from app.models.refresh_token import RefreshToken
from app.models.revoked_tokens import RevokedToken
from app.security import (
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)


class InvalidRefreshToken(Exception):
    pass


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def authenticate_user(db: Session, email: str, password: str) -> Employee | None:
    normalized_email = email.strip().lower()

    employee = (
        db.query(Employee)
        .filter(Employee.email == normalized_email)
        .first()
    )
    if employee is None:
        return None

    if not employee.is_active:
        return None

    if not verify_password(password, employee.password_hash):
        return None

    return employee


# ................. for logout (access token jti) ..............
def revoke_token(db: Session, jti: str, expires_at: datetime) -> None:
    existing = (
        db.query(RevokedToken)
        .filter(RevokedToken.jti == jti)
        .first()
    )
    if existing is None:
        revoked = RevokedToken(
            jti=jti,
            expires_at=expires_at,
        )
        db.add(revoked)
        db.commit()


def is_token_revoked(db: Session, jti: str) -> bool:
    existing = (
        db.query(RevokedToken)
        .filter(RevokedToken.jti == jti)
        .first()
    )
    return existing is not None


# ................. for refresh token lifecycle ..............
def issue_refresh_token(db: Session, employee_id: int) -> str:
    plain_token = generate_refresh_token()
    token_hash = hash_refresh_token(plain_token)
    now_utc = datetime.now(timezone.utc)
    expires_at = now_utc + timedelta(days=settings.refresh_token_expire_days)

    refresh_token_row = RefreshToken(
        employee_id=employee_id,
        token_hash=token_hash,
        expires_at=expires_at,
        revoked_at=None,
    )
    db.add(refresh_token_row)
    return plain_token


def rotate_refresh_token(db: Session, plain_token: str) -> tuple[Employee, str]:
    token_hash = hash_refresh_token(plain_token)
    token_row = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .first()
    )
    if token_row is None:
        raise InvalidRefreshToken("Invalid refresh token")

    now_utc = datetime.now(timezone.utc)

    if token_row.revoked_at is not None:
        raise InvalidRefreshToken("Refresh token has been revoked")

    if _as_utc(token_row.expires_at) <= now_utc:
        raise InvalidRefreshToken("Refresh token has expired")

    employee = (
        db.query(Employee)
        .filter(Employee.id == token_row.employee_id)
        .first()
    )
    if employee is None or not employee.is_active:
        raise InvalidRefreshToken("Employee not found or inactive")

    token_row.revoked_at = now_utc
    new_plain_token = issue_refresh_token(db=db, employee_id=employee.id)

    db.commit()
    return employee, new_plain_token


def revoke_refresh_token(db: Session, plain_token: str) -> None:
    token_hash = hash_refresh_token(plain_token)
    token_row = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .first()
    )
    if token_row is None:
        return

    if token_row.revoked_at is None:
        token_row.revoked_at = datetime.now(timezone.utc)
        db.commit()