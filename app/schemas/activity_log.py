from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class ActivityLogCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)

# .............GET /activity-logs/mine...........
class ActivityLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    log_date: date
    content: str
    review_status: str
    review_comment: str | None = None
    created_at: datetime
    updated_at: datetime

# .......................GET /activity-logs/team...........
class TeamLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
    full_name: str
    log_date: date
    status: Literal["submitted", "missing"]
    log: ActivityLogResponse | None = None