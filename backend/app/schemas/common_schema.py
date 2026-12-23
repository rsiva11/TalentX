"""Shared API validation and MongoDB serialization primitives.""" 
from datetime import datetime, timezone
from typing import Annotated

from bson import ObjectId
from pydantic import (
    AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field,
    StringConstraints, field_validator,
)


def normalize_object_id(value: object) -> str:
    if isinstance(value, ObjectId):
        return str(value)
    if not isinstance(value, str) or not ObjectId.is_valid(value):
        raise ValueError("Invalid MongoDB ObjectId")
    return str(ObjectId(value))


ObjectIdString = Annotated[
    str,
    StringConstraints(pattern=r"^[0-9a-f]{24}$"),
    BeforeValidator(normalize_object_id),
]


class BaseRequest(BaseModel):
    """Reject unknown request fields; individual fields define coercion rules."""
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class BaseResponse(BaseModel):
    """Serialize explicitly declared fields only, never raw database documents."""
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class DocumentResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias=AliasChoices("_id", "id"))
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        # PyMongo returns naive UTC datetimes by default.
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class TenantDocumentResponse(DocumentResponse):
    tenant_id: ObjectIdString


class PaginationRequest(BaseRequest):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
