"""Shared service helpers. Domain services must enforce authorization and rules.""" 
from typing import Generic, TypeVar

from app.core.exceptions import NotFoundException
from app.repositories.base_repository import BaseRepository, Document

RepositoryT = TypeVar("RepositoryT", bound=BaseRepository)


class BaseService(Generic[RepositoryT]):
    def __init__(self, repository: RepositoryT):
        self.repository = repository

    async def require_resource(self, resource_id: str, *, session=None) -> Document:
        """Load a resource within the repository scope or raise a domain error."""
        document = await self.repository.get_by_id(resource_id, session=session)
        if document is None:
            raise NotFoundException()
        return document
