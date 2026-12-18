from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmailSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    digest_hour: int
    digest_minute: int
    timezone: str
    sender_name: str
    sender_email: str
    enabled: bool
    updated_at: datetime | None = None


class EmailSettingsUpdate(BaseModel):
    digest_hour: int | None = Field(default=None, ge=0, le=23)
    digest_minute: int | None = Field(default=None, ge=0, le=59)
    timezone: str | None = Field(default=None, max_length=64)
    sender_name: str | None = Field(default=None, min_length=1, max_length=100)
    sender_email: EmailStr | None = None
    enabled: bool | None = None