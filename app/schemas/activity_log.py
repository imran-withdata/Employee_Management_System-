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
    log_date: datetime
    content: str
    review_status: str | None = None
    review_comment: str | None = None
    created_at: datetime | None = None
    updated_at: datetime
    reviewed_at: datetime | None = None



# .......................GET /activity-logs/team...........
class TeamLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
    full_name: str
    log_date: date
    status: Literal["submitted", "missing"]
    log: ActivityLogResponse | None = None

# .......................PATCH /activity-logs/{id}/review.........
class ReviewRequest(BaseModel):
    review_status: Literal["reviewed", "follow_up_needed"]
    comment: str | None = Field(default=None, max_length=1000)



# ......................GET /activity-logs/completion..............
class DepartmentCompletion(BaseModel):
    department_id: int | None = None
    department_name: str | None = None
    total: int
    submitted: int
    missing: int
    completion_percent: float


class CompletionSummary(BaseModel):
    log_date: date
    total: int
    submitted: int
    missing: int
    completion_percent: float
    by_department: list[DepartmentCompletion]

