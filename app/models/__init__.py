from app.models.department import Department
from app.models.employee import Employee

from app.models.revoked_tokens import RevokedToken

from app.models.audit_event import AuditEvent  

from app.models.activity_log import ActivityLog

from app.models.refresh_token import RefreshToken  

from app.models.password_reset_token import PasswordResetToken  # noqa: F401

from app.models.notification import Notification  # noqa: F401

from app.models.digest_job import DigestJob


__all__ = ["Department", "Employee", "RevokedToken", "AuditEvent","ActivityLog","RefreshToken", "PasswordResetToken", "Notification","EmailSettings", "DigestJob"]

"""
# Check command
python -c "from app.database import Base; import app.models; print(sorted(Base.metadata.tables.keys()))"
"""



# python -m scripts.create_tables