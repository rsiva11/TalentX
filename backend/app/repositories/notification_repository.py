
"""Recipient-scoped inbox, atomic read operations and event idempotency."""

from __future__ import annotations

from datetime import datetime, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class NotificationRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.NOTIFICATIONS.value]
        self.memberships = db[CollectionName.MEMBERSHIPS.value]
        self.users = db[CollectionName.USERS.value]

    async def emit(
        self,
        recipient_id: ObjectId,
        kind: str,
        title: str,
        message: str,
        resource_type: str,
        resource_id: ObjectId,
        event_key: str,
        tenant_id: ObjectId | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)

        await self.collection.update_one(
            {
                "recipient_id": recipient_id,
                "event_key": event_key,
            },
            {
                "$setOnInsert": {
                    "recipient_id": recipient_id,
                    "event_key": event_key,
                    "tenant_id": tenant_id,
                    "type": kind,
                    "title": title,
                    "message": message,
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                    "read_at": None,
                    "created_at": now,
                    "updated_at": now,
                }
            },
            upsert=True,
        )

    async def list(
        self,
        recipient_id: ObjectId,
        unread_only: bool,
        limit: int,
        offset: int,
    ) -> tuple[list[dict], int, int]:
        query: dict = {"recipient_id": recipient_id}

        if unread_only:
            query["read_at"] = None

        total = await self.collection.count_documents(query)

        unread = await self.collection.count_documents(
            {
                "recipient_id": recipient_id,
                "read_at": None,
            }
        )

        records = await (
            self.collection.find(query)
            .sort(
                [
                    ("created_at", -1),
                    ("_id", -1),
                ]
            )
            .skip(offset)
            .limit(limit)
            .to_list(length=limit)
        )

        return records, total, unread

    async def mark_read(
        self,
        recipient_id: ObjectId,
        notification_id: ObjectId,
    ) -> dict | None:
        now = datetime.now(timezone.utc)

        await self.collection.update_one(
            {
                "_id": notification_id,
                "recipient_id": recipient_id,
                "read_at": None,
            },
            {
                "$set": {
                    "read_at": now,
                    "updated_at": now,
                }
            },
        )

        return await self.collection.find_one(
            {
                "_id": notification_id,
                "recipient_id": recipient_id,
            }
        )

    async def mark_all_read(
        self,
        recipient_id: ObjectId,
    ) -> int:
        now = datetime.now(timezone.utc)

        result = await self.collection.update_many(
            {
                "recipient_id": recipient_id,
                "read_at": None,
            },
            {
                "$set": {
                    "read_at": now,
                    "updated_at": now,
                }
            },
        )

        return result.modified_count

    async def organization_admins(
        self,
        tenant_id: ObjectId,
    ) -> list[ObjectId]:
        members = await self.memberships.find(
            {
                "tenant_id": tenant_id,
                "status": "active",
                "role": "organization_admin",
            },
            {
                "user_id": 1,
            },
        ).to_list(length=200)

        ids = list({m["user_id"] for m in members})

        if not ids:
            return []

        admins = await self.users.find(
            {
                "_id": {"$in": ids},
                "is_active": True,
                "account_type": "organization_admin",
            },
            {
                "_id": 1,
            },
        ).to_list(length=200)

        return [admin["_id"] for admin in admins]

    async def platform_supporters(self) -> list[ObjectId]:
        staff = await (
            self.users.find(
                {
                    "is_active": True,
                    "platform_role": {
                        "$in": [
                            "platform_admin",
                            "platform_supporter",
                        ]
                    },
                },
                {
                    "_id": 1,
                },
            )
            .limit(200)
            .to_list(length=200)
        )

        return [user["_id"] for user in staff]

    async def organization_recruiters(
        self,
        tenant_id: ObjectId,
    ) -> list[ObjectId]:
        members = await (
            self.memberships.find(
                {
                    "tenant_id": tenant_id,
                    "status": "active",
                    "role": "recruiter",
                },
                {
                    "user_id": 1,
                },
            )
            .limit(200)
            .to_list(length=200)
        )

        ids = list({m["user_id"] for m in members})

        if not ids:
            return []

        users = await (
            self.users.find(
                {
                    "_id": {"$in": ids},
                    "is_active": True,
                    "account_type": "hr",
                },
                {
                    "_id": 1,
                },
            )
            .limit(200)
            .to_list(length=200)
        )

        return [user["_id"] for user in users]
