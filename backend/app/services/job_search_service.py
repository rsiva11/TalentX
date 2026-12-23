"""Published job discovery without exposing private organization drafts.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundException
from app.repositories.job_search_repository import JobSearchRepository
from app.schemas.job_schema import EmploymentType, WorkMode
from app.schemas.job_search_schema import JobSearchResponse, PublicJobResponse


class JobSearchService:
    def __init__(self, db: AsyncDatabase):
        self.repository = JobSearchRepository(db)

    async def search(self, *, q: str | None, location: str | None,
                     skill: str | None, employment_type: EmploymentType | None,
                     work_mode: WorkMode | None, experience_years: int | None,
                     organization_id: ObjectId | None, limit: int,
                     offset: int) -> JobSearchResponse:
        criteria = self.repository.criteria(
            q=q, location=location, skill=skill,
            employment_type=employment_type, work_mode=work_mode,
            experience_years=experience_years, organization_id=organization_id,
        )
        jobs, total = await self.repository.search(criteria, limit, offset)
        return JobSearchResponse(
            jobs=[PublicJobResponse.model_validate(job) for job in jobs],
            total=total, limit=limit, offset=offset,
        )

    async def get(self, job_id: ObjectId) -> PublicJobResponse:
        job = await self.repository.get_published(job_id)
        if job is None:
            raise NotFoundException("Published job not found")
        return PublicJobResponse.model_validate(job)
