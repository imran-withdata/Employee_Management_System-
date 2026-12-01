from sqlalchemy.orm import Session

from app.models import Employee
from app.security import verify_password


def authenticate_user(db: Session, email: str, password: str) -> Employee | None:
    normalized_email = email.strip().lower() # Clean up and lowercase the email address


    employee= db.query(Employee).filter(Employee.email == normalized_email).first() # It searches the database for an employee with that email and retrieves the first match (or `None` if no match is found).
    if employee is None:
        return None

    if not employee.is_active: # If an employee's account is inactive, it will not allow login and will return 'None'.
        return None

    if not verify_password(password, employee.password_hash):
        return None
    
    return employee




from datetime import datetime

from app.models.revoked_tokens import RevokedToken

# ................. for logout..............
def revoke_token(db: Session, jti: str, expires_at: datetime) -> None:
    # If the `jti` is not already in the `revoked_tokens` list, it adds a new record and commits.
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
    # Returns True if present in the list, otherwise False.
    existing = (
        db.query(RevokedToken)
        .filter(RevokedToken.jti == jti)
        .first()
    )
    return existing is not None


