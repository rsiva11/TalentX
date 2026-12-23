"""Fetch and serialize bounded pages using the same scoped repository filter."""
from collections.abc import Mapping, Sequence
from typing import Any, TypeVar

from pydantic import BaseModel

from app.repositories.base_repository import BaseRepository
from app.schemas.query_schema import ListQuery
from app.schemas.response import PaginatedResponse
from app.utils.responses import paginated_response

T = TypeVar("T", bound=BaseModel) 


async def fetch_page(
    repository: BaseRepository, query: ListQuery, *,
    criteria: Mapping[str, Any], sort: Sequence[tuple[str, int]],
    response_schema: type[T], session=None,
) -> PaginatedResponse[T]:
    """Use server-built criteria only; count and page may differ under writes."""
    total = await repository.count(criteria, session=session)
    documents = await repository.find_many(
        criteria, offset=query.offset, limit=query.page_size,
        sort=sort, session=session,
    )
    data = [response_schema.model_validate(document) for document in documents]
    return paginated_response(data, query.page, query.page_size, total)
