from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: Literal[True] = True
    message: str = "Operation completed successfully"
    data: T


class ErrorDetail(BaseModel):
    code: str
    details: Any = None


class ErrorResponse(BaseModel):
    success: Literal[False] = False
    message: str
    error: ErrorDetail


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    success: Literal[True] = True
    message: str = "Resources retrieved successfully"
    data: list[T]
    pagination: PaginationMeta
