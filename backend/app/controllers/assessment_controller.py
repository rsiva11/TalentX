"""Assessment controller delegates all authorization to service."""
from app.services.assessment_service import AssessmentService


class AssessmentController:
    def __init__(self, service: AssessmentService):
        self.service = service

    async def create(self, token, tenant_id, body):
        return await self.service.create(token, tenant_id, body)

    async def generate_draft(self, token, tenant_id, body):
        return await self.service.generate_draft(token, tenant_id, body)

    async def list_for_job(self, token, tenant_id, job_id):
        return await self.service.list_for_job(token, tenant_id, job_id)

    async def review_ai_draft(self, token, tenant_id, assessment_id, questions):
        return await self.service.review_ai_draft(token, tenant_id, assessment_id, questions)

    async def publish(self, token, tenant_id, assessment_id):
        return await self.service.publish(token, tenant_id, assessment_id)

    async def close(self, token, tenant_id, assessment_id):
        return await self.service.close(token, tenant_id, assessment_id)

    async def results(self, token, tenant_id, assessment_id, limit, offset):
        return await self.service.results(token, tenant_id, assessment_id, limit, offset)

    async def candidate_assessments(self, token, application_id):
        return await self.service.candidate_assessments(token, application_id)

    async def submit(self, token, application_id, assessment_id, body):
        return await self.service.submit(token, application_id, assessment_id, body)

    async def my_result(self, token, application_id, assessment_id):
        return await self.service.my_result(token, application_id, assessment_id)
