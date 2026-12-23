"""Public search: return only published jobs from currently approved organizations."""
import re
 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.schemas.job_schema import EmploymentType, WorkMode


class JobSearchRepository:
    def __init__(self, db: AsyncDatabase):
        self.jobs = db[CollectionName.JOBS.value]

    @staticmethod
    def organization_lookup() -> list[dict]:
        return [
            {"$lookup": {
                "from": CollectionName.ORGANIZATIONS.value,
                "localField": "tenant_id",
                "foreignField": "_id",
                "as": "_company",
            }},
            {"$match": {"_company.status": "approved"}},
            {"$set": {"company_name": {"$arrayElemAt": ["$_company.name", 0]}}},
            {"$unset": "_company"},
        ]

    @staticmethod
    def criteria(*, q: str | None, location: str | None,
                 skill: str | None, employment_type: EmploymentType | None,
                 work_mode: WorkMode | None, experience_years: int | None,
                 organization_id: ObjectId | None) -> dict:
        selector: dict = {"status": "published"}
        if organization_id is not None:
            selector["tenant_id"] = organization_id
        if q:
            safe = re.escape(q.strip())
            selector["$or"] = [
                {"title": {"$regex": safe, "$options": "i"}},
                {"description": {"$regex": safe, "$options": "i"}},
            ]
        if location:
            selector["location"] = {"$regex": re.escape(location.strip()), "$options": "i"}
        if skill:
            selector["required_skills"] = {"$regex": "^" + re.escape(skill.strip()) + "$", "$options": "i"}
        if employment_type is not None:
            selector["employment_type"] = employment_type.value
        if work_mode is not None:
            selector["work_mode"] = work_mode.value
        if experience_years is not None:
            selector["experience_min_years"] = {"$lte": experience_years}
            selector["$and"] = [
                {"$or": [
                    {"experience_max_years": None},
                    {"experience_max_years": {"$gte": experience_years}},
                ]},
            ]
        return selector

    async def search(self, criteria: dict, limit: int, offset: int) -> tuple[list[dict], int]:
        pipeline = [
            {"$match": criteria},
            *self.organization_lookup(),
            {"$facet": {
                "items": [
                    {"$sort": {"published_at": -1, "_id": -1}},
                    {"$skip": offset},
                    {"$limit": limit},
                ],
                "count": [{"$count": "total"}],
            }},
        ]
        result = await self.jobs.aggregate(pipeline).to_list(length=1)
        if not result:
            return [], 0
        section = result[0]
        return section["items"], section["count"][0]["total"] if section["count"] else 0

    async def get_published(self, job_id: ObjectId) -> dict | None:
        pipeline = [
            {"$match": {"_id": job_id, "status": "published"}},
            *self.organization_lookup(),
            {"$limit": 1},
        ]
        items = await self.jobs.aggregate(pipeline).to_list(length=1)
        return items[0] if items else None
