from pydantic import BaseModel, ConfigDict, EmailStr, Field

from typing import Literal


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    department_id: int | None
    manager_id: int | None
    is_active: bool



class EmployeeCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(..., min_length=8)
    role: Literal["HR_ADMIN", "MANAGER","EMPLOYEE"]
    department_id: int | None = None
    manager_id: int | None = None
    