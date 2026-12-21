"""Async MongoDB persistence primitives; never expose directly as API endpoints."""
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo import ReturnDocument

from app.core.exceptions import BadRequestException

Document = dict[str, Any]


class BaseRepository:
    """Repository for a fixed collection, optionally scoped to a tenant.

    Filters and field names must be constructed by trusted application code,
    not passed through from HTTP requests. Authorization belongs to services.
    """

    def __init__(self, database: AsyncDatabase, collection_name: str, *,
                 tenant_id: ObjectId | None = None, tenant_required: bool = True):
        if tenant_required and not isinstance(tenant_id, ObjectId):
            raise ValueError("A valid tenant ObjectId is required")
        if not isinstance(collection_name, str) or not collection_name or collection_name.startswith("$"):\n            raise ValueError("Invalid collection name")\n        self._collection = database[collection_name]
        self._tenant_id = tenant_id

    def _filter(self, criteria: Mapping[str, Any]) -> Document:
        query = dict(criteria)
        if self._tenant_id is not None:
            return {"$and": [{"tenant_id": self._tenant_id}, query]}
        return query

    @staticmethod
    def _id(value: str | ObjectId) -> ObjectId:
        if isinstance(value, ObjectId):
            return value
        if not isinstance(value, str) or not ObjectId.is_valid(value):
            raise BadRequestException("Invalid resource identifier")
        return ObjectId(value)

    @staticmethod
    def _fields(data: Mapping[str, Any]) -> Document:
        reserved = {"_id", "tenant_id", "created_at", "updated_at"}
        if any(not isinstance(key, str) or key in reserved or
               key.startswith("$") or "." in key for key in data):
            raise BadRequestException("Invalid or reserved document field")
        return dict(data)

    async def create(self, data: Mapping[str, Any], *, session=None) -> Document:
        document = self._fields(data)
        now = datetime.now(timezone.utc)
        document.update(created_at=now, updated_at=now)
        if self._tenant_id is not None:
            document["tenant_id"] = self._tenant_id
        result = await self._collection.insert_one(document, session=session)
        document["_id"] = result.inserted_id
        return document

    async def get_by_id(self, resource_id: str | ObjectId, *, session=None) -> Document | None:
        return await self.find_one({"_id": self._id(resource_id)}, session=session)

    async def find_one(self, criteria: Mapping[str, Any], *, session=None) -> Document | None:
        return await self._collection.find_one(self._filter(criteria), session=session)

    async def find_many(self, criteria: Mapping[str, Any], *, offset: int = 0,
                        limit: int = 50, sort: Sequence[tuple[str, int]] = (("_id", 1),),
                        session=None) -> list[Document]:
        if offset < 0 or not 1 <= limit <= 100:
            raise BadRequestException("Invalid offset or limit")
        ordering = list(sort)
        if not any(field == "_id" for field, _ in ordering):
            ordering.append(("_id", 1))
        cursor = self._collection.find(self._filter(criteria), session=session)
        cursor = cursor.sort(ordering).skip(offset).limit(limit)
        return await cursor.to_list(length=limit)

    async def count(self, criteria: Mapping[str, Any], *, session=None) -> int:
        return await self._collection.count_documents(self._filter(criteria), session=session)

    async def update_by_id(self, resource_id: str | ObjectId, changes: Mapping[str, Any],
                           *, session=None) -> Document | None:
        fields = self._fields(changes)
        if not fields:
            raise BadRequestException("No update fields supplied")
        fields["updated_at"] = datetime.now(timezone.utc)
        return await self._collection.find_one_and_update(
            self._filter({"_id": self._id(resource_id)}), {"$set": fields},
            return_document=ReturnDocument.AFTER, session=session,
        )

    async def delete_by_id(self, resource_id: str | ObjectId, *, session=None) -> bool:
        result = await self._collection.delete_one(
            self._filter({"_id": self._id(resource_id)}), session=session,
        )
        return result.deleted_count == 1
