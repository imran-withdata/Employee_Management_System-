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



#......................PATCH /employees/{id}.............

from pydantic import BaseModel, EmailStr

RoleType = Literal["HR_ADMIN", "MANAGER", "EMPLOYEE"]

class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    role: RoleType | None = None
    department_id: int | None = None

# .....................For PATCH /employees/{id}/manager.........
from pydantic import BaseModel, Field
class ManagerAssign(BaseModel):
    manager_id: int = Field(..., gt=0)