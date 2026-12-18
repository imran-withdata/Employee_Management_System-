from sqlalchemy import Column,Boolean,UniqueConstraint, Date, DateTime, ForeignKey, Integer, String, Text, func

from app.database import Base

class EmailSettings(Base):
    __tablename__ = "email_settings"

    id = Column(Integer, primary_key=True )
    digest_hour = Column(Integer, nullable=False, default=17)
    digest_minute = Column(Integer, nullable=False, default=30)
    timezone = Column(String(64), nullable=False)
    sender_name = Column(String(100), nullable=False)
    sender_email = Column(String(255), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    updated_by = Column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )