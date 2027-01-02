"""Organization-scoped recruitment staff contracts."""
from typing import Literal
from pydantic import Field
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString

class StaffMember(BaseResponse):
    id: ObjectIdString
    user_id: ObjectIdString
    full_name: str
    email: str
    status: Literal["active", "suspended"]
    department: str = ""

class StaffPage(BaseResponse):
    members: list[StaffMember]
    total: int

class StaffUpdate(BaseRequest):
    status: Literal["active", "suspended"]
    department: str = Field(default="", max_length=120)
