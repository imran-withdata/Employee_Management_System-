from datetime import datetime, timezone

from sqlalchemy import Column,UniqueConstraint, Date, DateTime, ForeignKey, Integer, String, Text, func

from app.database import Base

class ActivityLog(Base):
    __tablename__ = "activity_logs"

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "log_date",
            name="uq_activity_logs_employee_date",
        ),
    )
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer,ForeignKey("employees.id", ondelete="CASCADE"),nullable=False,index=True,)
    log_date = Column(Date, nullable=False, index=True)
    content = Column(Text, nullable=False)
    review_status = Column(String(30), default="none", nullable=False)
    review_comment = Column(Text, nullable=True)
    reviewed_by = Column(Integer,ForeignKey("employees.id", ondelete="SET NULL"),nullable=True,index=True,)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True),server_default=func.now(),nullable=False,)
    updated_at = Column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now(),nullable=False,)

