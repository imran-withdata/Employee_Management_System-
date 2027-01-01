from datetime import date

from pydantic import BaseModel, ConfigDict


class DigestRequest(BaseModel):
    log_date: date | None = None


class DigestPreviewItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    manager_id: int
    manager_name: str
    subject: str
    body: str
    submitted_count: int
    missing_count: int


# ...............POST /admin/digests/run............

class DigestRunItem(BaseModel):
    manager_id: int
    status: str
    attempts: int


class DigestRunResponse(BaseModel):
    log_date: date
    total_managers: int
    sent: int
    failed: int
    already_sent: int
    in_progress: int
    gave_up: int
    items: list[DigestRunItem]