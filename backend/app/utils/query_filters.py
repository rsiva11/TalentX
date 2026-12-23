"""Build MongoDB queries from validated values and trusted domain allowlists.""" 
import math
import re
from collections.abc import Collection, Sequence
from typing import Any

from bson import ObjectId

from app.core.exceptions import BadRequestException
from app.schemas.query_schema import FilterItem, ListQuery

_RESERVED = {"tenant_id", "_id"}
_FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")


def _allowed(field: str, fields: Collection[str], *, allow_id: bool = False) -> bool:
    return (field in fields and _FIELD.fullmatch(field) is not None
            and (field not in _RESERVED or (allow_id and field == "_id")))


def build_filter(
    query: ListQuery, *, filters: Sequence[FilterItem] = (),
    allowed_filters: Collection[str] = (),
    search_fields: Collection[str] = (),
    object_id_fields: Collection[str] = (),
) -> dict[str, Any]:
    if len(filters) > 10:
        raise BadRequestException("Too many filters")
    criteria: dict[str, Any] = {}
    for item in filters:
        field, value = item.field, item.value
        if not _allowed(field, allowed_filters) or field in criteria:
            raise BadRequestException("Unsupported or duplicate filter field")
        if type(value) not in (str, int, float, bool):
            raise BadRequestException("Invalid filter value")
        if isinstance(value, str) and len(value) > 256:
            raise BadRequestException("Filter value is too long")
        if isinstance(value, float) and not math.isfinite(value):
            raise BadRequestException("Invalid numeric filter")
        if type(value) is int and not -(2**63) <= value < 2**63:
            raise BadRequestException("Numeric filter out of range")
        if field in object_id_fields:
            if not isinstance(value, str) or not ObjectId.is_valid(value):
                raise BadRequestException("Invalid filter identifier")
            value = ObjectId(value)
        criteria[field] = value
    if query.search is not None:
        if not search_fields or any(not _allowed(f, search_fields) for f in search_fields):
            raise BadRequestException("Search is not supported")
        pattern = re.escape(query.search)
        criteria["$or"] = [
            {field: {"$regex": pattern, "$options": "i"}}
            for field in sorted(search_fields)
        ]
    return criteria


def build_sort(query: ListQuery, *, allowed_fields: Collection[str]) -> list[tuple[str, int]]:
    if not _allowed(query.sort_by, allowed_fields, allow_id=True):
        raise BadRequestException("Unsupported sort field")
    direction = 1 if query.sort_order == "asc" else -1
    ordering = [(query.sort_by, direction)]
    if query.sort_by != "_id":
        ordering.append(("_id", direction))
    return ordering
