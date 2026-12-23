"""Reusable list-query parameters; domain services supply field allowlists.""" 
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.schemas.common_schema import BaseRequest, PaginationRequest

FieldName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")]
FilterValue = str | int | float | bool


class FilterItem(BaseRequest):
    field: FieldName
    value: FilterValue


class ListQuery(PaginationRequest):
    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None
    sort_by: FieldName = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"

    @model_validator(mode="after")
    def bound_offset(self):
        if self.offset > 100_000:
            raise ValueError("Pagination offset exceeds supported limit")
        return self


class FilteredListQuery(ListQuery):
    """For structured request bodies; GET routes can use ListQuery directly."""
    filters: list[FilterItem] = Field(default_factory=list, max_length=10)
