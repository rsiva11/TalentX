"""Identity lookup only; authorization is resolved in services."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase 

from app.database.collections import CollectionName


class UserRepository:
    def __init__(self, database: AsyncDatabase):
        self.collection = database[CollectionName.USERS.value]

    async def by_email(self, email: str) -> dict | None:
        return await self.collection.find_one({"email": email})

    async def by_id(self, user_id: ObjectId) -> dict | None:
        return await self.collection.find_one({"_id": user_id})
