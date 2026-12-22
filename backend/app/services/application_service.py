"""Self-service job applications; no HR or tenant permissions granted to candidates."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.repositories.application_repository import ApplicationRepository
from app.repositories.audit_repository import AuditEvent, AuditRepository
from app.repositories.user_repository import UserRepository
from app.schemas.application_schema import ApplicationResponse, ApplicationSubmit, MyApplicationsResponse
from app.security.jwt_manager import decode_access_token


class ApplicationService:
    def __init__(self, db: AsyncDatabase):
        self.repository = ApplicationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditRepository(db)

    async def _candidate(self, token: str) -> ObjectId:
        user_id = decode_access_token(token)
        user = await self.users.by_id(user_id)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException()
        if user.get("account_type") != "candidate" or user.get("email_verified") is not True:
            raise ForbiddenException("Verified candidate account required")
        return user_id

    async def submit(self, token: str, job_id: ObjectId,
                     body: ApplicationSubmit) -> ApplicationResponse:
        candidate_id = await self._candidate(token)
        job = await self.repository.open_job(job_id)
        if job is None:
            raise NotFoundException("Open job not found")
        try:
            doc = await self.repository.create(
                job=job, candidate_id=candidate_id, cover_letter=body.cover_letter,
            )
        except DuplicateKeyError:
            raise ConflictException("You have already applied for this job") from None
        await self.audit.record(
            AuditEvent.APPLICATION_SUBMITTED, actor_id=candidate_id,
            target_id=doc["_id"], tenant_id=job["tenant_id"],
        )
        return ApplicationResponse.model_validate(doc)

    async def mine(self, token: str, limit: int, offset: int) -> MyApplicationsResponse:
        candidate_id = await self._candidate(token)
        docs, total = await self.repository.list_for_candidate(candidate_id, limit, offset)
        return MyApplicationsResponse(
            applications=[ApplicationResponse.model_validate(doc) for doc in docs],
            total=total, limit=limit, offset=offset,
        )

    async def get_mine(self, token: str, application_id: ObjectId) -> ApplicationResponse:
        candidate_id = await self._candidate(token)
        doc = await self.repository.get_for_candidate(candidate_id, application_id)
        if doc is None:
            raise NotFoundException("Application not found")
        return ApplicationResponse.model_validate(doc)
