"""Public published-job search controller."""
from bson import ObjectId

from app.schemas.job_schema import EmploymentType, WorkMode
from app.services.job_search_service import JobSearchService
from app.utils.responses import success_response
 

class JobSearchController:
    def __init__(self, service: JobSearchService):
        self.service = service

    async def search(self, *, q: str | None, location: str | None, skill: str | None,
                     employment_type: EmploymentType | None, work_mode: WorkMode | None,
                     experience_years: int | None, organization_id: ObjectId | None,
                     limit: int, offset: int):
        result = await self.service.search(
            q=q, location=location, skill=skill, employment_type=employment_type,
            work_mode=work_mode, experience_years=experience_years,
            organization_id=organization_id, limit=limit, offset=offset,
        )
        return success_response(result, "Published jobs retrieved")

    async def get(self, job_id: ObjectId):
        return success_response(await self.service.get(job_id), "Published job retrieved")
