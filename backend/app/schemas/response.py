from typing import Any, Generic, Literal, TypeVar 

from pydantic import Field

from app.schemas.common_schema import BaseResponse

T = TypeVar("T")


class SuccessResponse(BaseResponse, Generic[T]):
    success: Literal[True] = True
    message: str = "Operation completed successfully"
    data: T


class ErrorDetail(BaseResponse):
    code: str
    details: Any = None


class ErrorResponse(BaseResponse):
    success: Literal[False] = False
    message: str
    error: ErrorDetail


class PaginationMeta(BaseResponse):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class PaginatedResponse(BaseResponse, Generic[T]):
    success: Literal[True] = True
    message: str = "Resources retrieved successfully"
    data: list[T]
    pagination: PaginationMeta
