"""Recruitment-only assessments: HR publishes, applicants answer, HR reviews scores.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.audit_repository import AuditEvent, AuditRepository
from app.repositories.user_repository import UserRepository
from app.schemas.assessment_schema import (
    AssessmentCreate, AssessmentManagement, AssessmentPublic,
    AssessmentQuestionPublic, AssessmentSubmission, AssessmentAttemptResponse,
    AssessmentAttemptList,
)
from app.security.jwt_manager import decode_access_token
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context


def public_assessment(doc: dict) -> AssessmentPublic:
    return AssessmentPublic(
        id=str(doc["_id"]), job_id=str(doc["job_id"]), title=doc["title"],
        instructions=doc["instructions"], status=doc["status"],
        questions=[
            AssessmentQuestionPublic(number=i, prompt=q["prompt"], options=q["options"],
                                     points=q["points"])
            for i, q in enumerate(doc["questions"])
        ],
        total_points=sum(q["points"] for q in doc["questions"]),
    )


def management_assessment(doc: dict) -> AssessmentManagement:
    view = public_assessment(doc)
    return AssessmentManagement(**view.model_dump(), answer_key=[
        q["correct_index"] for q in doc["questions"]
    ])


def attempt_response(doc: dict) -> AssessmentAttemptResponse:
    return AssessmentAttemptResponse(
        id=str(doc["_id"]), assessment_id=str(doc["assessment_id"]),
        application_id=str(doc["application_id"]), candidate_id=str(doc["candidate_id"]),
        score=doc["score"], total_points=doc["total_points"],
        submitted_at=doc["submitted_at"],
    )


class AssessmentService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.repo = AssessmentRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditRepository(db)

    async def _recruiter(self, token: str, tenant_id: ObjectId):
        actor = await resolve_tenant_context(self.db, token, tenant_id,
                                             permission=Permission.APPLICATIONS_REVIEW)
        if actor.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("HR recruiter role required")
        return actor

    async def create(self, token: str, tenant_id: ObjectId,
                     body: AssessmentCreate, *, ai_generated: bool = False) -> AssessmentManagement:
        actor = await self._recruiter(token, tenant_id)
        job_id = ObjectId(body.job_id)
        if await self.repo.job(tenant_id, job_id) is None:
            raise NotFoundException("Job not found in organization")
        doc = await self.repo.create(tenant_id, actor.user_id, {
            **body.model_dump(mode="json"), "job_id": job_id,
            "ai_generated": ai_generated, "answer_key_reviewed": not ai_generated,
        })
        await self.audit.record(AuditEvent.ASSESSMENT_CREATED, actor_id=actor.user_id,
                                target_id=doc["_id"], tenant_id=tenant_id)
        return management_assessment(doc)

    async def generate_draft(self, token: str, tenant_id: ObjectId, body):
        """Only an authorized HR recruiter may generate an unpublished draft."""
        from app.orchestration.workflows.questionnaire_graph import generate_questionnaire
        from app.schemas.assessment_schema import AssessmentQuestionCreate
        await self._recruiter(token, tenant_id)
        job = await self.repo.job(tenant_id, ObjectId(body.job_id))
        if job is None:
            raise NotFoundException("Job not found in organization")
        if not job.get("required_skills"):
            raise ConflictException("Add required skills before generating questions")
        result = await generate_questionnaire(
            job, count=body.count, difficulty=body.difficulty,
        )
        questions = [
            AssessmentQuestionCreate(
                prompt=question.prompt, options=question.options,
                correct_index=question.correct_index, points=1,
            ) for question in result.questions
        ]
        assessment = AssessmentCreate(
            job_id=body.job_id,
            title=("AI draft - " + job["title"])[:160],
            instructions="Recruiter must independently verify questions and answer key before publishing.",
            questions=questions,
        )
        return await self.create(token, tenant_id, assessment, ai_generated=True)

    async def list_for_job(self, token: str, tenant_id: ObjectId,
                           job_id: ObjectId) -> list[AssessmentPublic]:
        await resolve_tenant_context(self.db, token, tenant_id,
                                     permission=Permission.APPLICATIONS_REVIEW)
        if await self.repo.job(tenant_id, job_id) is None:
            raise NotFoundException("Job not found")
        return [public_assessment(doc) for doc in await self.repo.list_for_job(tenant_id, job_id)]

    async def review_ai_draft(self, token: str, tenant_id: ObjectId,
                              assessment_id: ObjectId, questions) -> AssessmentManagement:
        """HR must explicitly submit a verified answer key and full revised MCQs."""
        await self._recruiter(token, tenant_id)
        doc = await self.repo.get(tenant_id, assessment_id)
        if doc is None:
            raise NotFoundException("Assessment not found")
        if not doc.get("ai_generated") or doc.get("status") != "draft":
            raise ConflictException("Only AI-generated draft assessments can be reviewed")
        if len(questions) != len(doc["questions"]):
            raise ConflictException("Review must include every original question")
        updated = await self.repo.review_ai_draft(
            tenant_id, assessment_id, [q.model_dump(mode="json") for q in questions]
        )
        if updated is None:
            raise ConflictException("Assessment was modified; reload and retry")
        return management_assessment(updated)

    async def publish(self, token: str, tenant_id: ObjectId,
                      assessment_id: ObjectId) -> AssessmentPublic:
        actor = await self._recruiter(token, tenant_id)
        doc = await self.repo.get(tenant_id, assessment_id)
        if doc is None:
            raise NotFoundException("Assessment not found")
        if doc.get("ai_generated") and not doc.get("answer_key_reviewed"):
            raise ConflictException("Review the AI-generated question and answer key before publishing")
        job = await self.repo.job(tenant_id, doc["job_id"])
        if job is None or job["status"] != "published":
            raise ConflictException("Job must be published before assessment publishing")
        updated = await self.repo.transition(tenant_id, assessment_id, "draft", "published")
        if updated is None:
            raise ConflictException("Only draft assessments can be published")
        await self.audit.record(AuditEvent.ASSESSMENT_PUBLISHED, actor_id=actor.user_id,
                                target_id=assessment_id, tenant_id=tenant_id)
        return public_assessment(updated)

    async def close(self, token: str, tenant_id: ObjectId,
                    assessment_id: ObjectId) -> AssessmentPublic:
        actor = await self._recruiter(token, tenant_id)
        updated = await self.repo.transition(tenant_id, assessment_id, "published", "closed")
        if updated is None:
            raise ConflictException("Only published assessments can be closed")
        await self.audit.record(AuditEvent.ASSESSMENT_CLOSED, actor_id=actor.user_id,
                                target_id=assessment_id, tenant_id=tenant_id)
        return public_assessment(updated)

    async def _candidate(self, token: str) -> ObjectId:
        owner = decode_access_token(token)
        user = await self.users.by_id(owner)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException()
        if user.get("account_type") != "candidate" or user.get("email_verified") is not True:
            raise ForbiddenException("Verified candidate required")
        return owner

    async def candidate_assessments(self, token: str, application_id: ObjectId) -> list[AssessmentPublic]:
        owner = await self._candidate(token)
        application = await self.repo.application(owner, application_id)
        if application is None:
            raise NotFoundException("Application not found")
        if application.get("status") == "rejected" or not await self.repo.approved(application["tenant_id"]):
            return []
        docs = await self.repo.list_for_job(application["tenant_id"], application["job_id"])
        return [public_assessment(doc) for doc in docs if doc["status"] == "published"]

    async def submit(self, token: str, application_id: ObjectId,
                     assessment_id: ObjectId, body: AssessmentSubmission) -> AssessmentAttemptResponse:
        owner = await self._candidate(token)
        application = await self.repo.application(owner, application_id)
        if application is None:
            raise NotFoundException("Application not found")
        if application.get("status") == "rejected" or not await self.repo.approved(application["tenant_id"]):
            raise ForbiddenException("Assessment is not available")
        assessment = await self.repo.get(application["tenant_id"], assessment_id)
        if assessment is None or assessment["job_id"] != application["job_id"] or assessment["status"] != "published":
            raise NotFoundException("Published assessment not found for this application")
        questions = assessment["questions"]
        supplied = {answer.number: answer.selected_index for answer in body.answers}
        if set(supplied) != set(range(len(questions))):
            raise ConflictException("Answer every assessment question exactly once")
        if any(answer >= len(questions[number]["options"]) for number, answer in supplied.items()):
            raise ConflictException("Selected option is invalid")
        score = sum(q["points"] for number, q in enumerate(questions)
                    if supplied[number] == q["correct_index"])
        result = {
            "tenant_id": application["tenant_id"], "job_id": application["job_id"],
            "application_id": application_id, "assessment_id": assessment_id,
            "candidate_id": owner,
            "answers": [{"number": number, "selected_index": supplied[number]}
                        for number in sorted(supplied)],
            "score": score, "total_points": sum(q["points"] for q in questions),
        }
        try:
            attempt = await self.repo.submit(result)
        except DuplicateKeyError:
            raise ConflictException("Assessment already submitted for this application") from None
        await self.audit.record(AuditEvent.ASSESSMENT_SUBMITTED, actor_id=owner,
                                target_id=attempt["_id"], tenant_id=application["tenant_id"])
        return attempt_response(attempt)

    async def my_result(self, token: str, application_id: ObjectId,
                        assessment_id: ObjectId) -> AssessmentAttemptResponse:
        owner = await self._candidate(token)
        attempt = await self.repo.candidate_attempt(owner, application_id, assessment_id)
        if attempt is None:
            raise NotFoundException("Assessment submission not found")
        return attempt_response(attempt)

    async def results(self, token: str, tenant_id: ObjectId, assessment_id: ObjectId,
                      limit: int, offset: int) -> AssessmentAttemptList:
        await resolve_tenant_context(self.db, token, tenant_id,
                                     permission=Permission.APPLICATIONS_REVIEW)
        if await self.repo.get(tenant_id, assessment_id) is None:
            raise NotFoundException("Assessment not found")
        docs, total = await self.repo.list_attempts(tenant_id, assessment_id, limit, offset)
        return AssessmentAttemptList(
            attempts=[attempt_response(doc) for doc in docs],
            total=total, limit=limit, offset=offset,
        )
