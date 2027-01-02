"""Organization department catalogue, independent of membership permissions."""
from typing import Literal
from pydantic import Field, field_validator
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString

class DepartmentInput(BaseRequest):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Department name too short")
        return value

class DepartmentUpdate(DepartmentInput):
    status: Literal["active", "archived"]

class DepartmentResponse(BaseResponse):
    id: ObjectIdString
    name: str
    description: str
    status: Literal["active", "archived"]
