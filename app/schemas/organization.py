from typing import Literal

from pydantic import BaseModel, Field

RoleType = Literal["HR_ADMIN", "MANAGER", "EMPLOYEE"]


class OrgNode(BaseModel):
    id: int
    full_name: str
    role: RoleType
    department_id: int | None = None
    children: list["OrgNode"] = Field(default_factory=list)


OrgNode.model_rebuild()