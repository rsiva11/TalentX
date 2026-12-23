from math import ceil
from typing import Any, TypeVar 

from app.schemas.response import (
    ErrorDetail, ErrorResponse, PaginatedResponse, PaginationMeta, SuccessResponse,
)

T = TypeVar("T")


def success_response(data: T, message: str = "Operation completed successfully") -> SuccessResponse[T]:
    return SuccessResponse(message=message, data=data)


def error_response(message: str, code: str, details: Any = None) -> ErrorResponse:
    return ErrorResponse(message=message, error=ErrorDetail(code=code, details=details))


def paginated_response(
    data: list[T], page: int, page_size: int, total_items: int,
    message: str = "Resources retrieved successfully",
) -> PaginatedResponse[T]:
    if page < 1:
        raise ValueError("Page must be at least 1")
    if page_size < 1:
        raise ValueError("Page size must be at least 1")
    if total_items < 0:
        raise ValueError("Total items cannot be negative")
    return PaginatedResponse(
        message=message, data=data,
        pagination=PaginationMeta(
            page=page, page_size=page_size, total_items=total_items,
            total_pages=ceil(total_items / page_size),
        ),
    )
