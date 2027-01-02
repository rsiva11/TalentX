"""Explicit projections and bounded literal prefix searches."""
import re
from app.database.collections import CollectionName

class DirectoryRepository:
    def __init__(self, db):
        self.companies = db[CollectionName.ORGANIZATIONS.value]
        self.users = db[CollectionName.USERS.value]

    async def company_page(self, q, status, limit, offset):
        query = {}
        if status:
            query["status"] = status
        if q:
            query["name"] = {"$regex": "^" + re.escape(q), "$options": "i"}
        projection = {"_id": 1, "name": 1, "status": 1, "admin_email": 1, "website": 1}
        return await self._page(self.companies, query, projection, limit, offset)

    async def user_page(self, q, account_type, limit, offset):
        query = {}
        if account_type:
            query["account_type"] = account_type
        if q:
            query["email"] = {"$regex": "^" + re.escape(q.lower())}
        projection = {"_id": 1, "email": 1, "full_name": 1, "account_type": 1,
                      "platform_role": 1, "is_active": 1, "email_verified": 1}
        return await self._page(self.users, query, projection, limit, offset)

    @staticmethod
    async def _page(collection, query, projection, limit, offset):
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValueError("Invalid directory page")
        rows = await collection.find(query, projection=projection).sort("_id", 1).skip(offset).limit(limit).max_time_ms(5000).to_list(length=limit)
        return rows, await collection.count_documents(query, maxTimeMS=5000)
