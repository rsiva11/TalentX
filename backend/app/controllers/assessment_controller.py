"""Assessment controller delegates all authorization to service."""
from app.services.assessment_service import AssessmentService
from app.utils.responses import success_response


class AssessmentController:
    def __init__(self, service: AssessmentService):
        self.service = service

    async def create(self, token, tenant_id, body):
        return success_response(await self.service.create(token, tenant_id, body), "Assessment draft created")

    async def generate_draft(self, token, tenant_id, body):
        return success_response(await self.service.generate_draft(token, tenant_id, body), "AI assessment draft created; review answer key before publishing")

    async def list_for_job(self, token, tenant_id, job_id):
        return success_response(await self.service.list_for_job(token, tenant_id, job_id))

    async def review_ai_draft(self, token, tenant_id, assessment_id, questions):
        return success_response(await self.service.review_ai_draft(token, tenant_id, assessment_id, questions), "AI question and answer key review recorded")

    async def publish(self, token, tenant_id, assessment_id):
        return success_response(await self.service.publish(token, tenant_id, assessment_id))

    async def close(self, token, tenant_id, assessment_id):
        return success_response(await self.service.close(token, tenant_id, assessment_id))

    async def results(self, token, tenant_id, assessment_id, limit, offset):
        return success_response(await self.service.results(token, tenant_id, assessment_id, limit, offset))

    async def candidate_assessments(self, token, application_id):
        return success_response(await self.service.candidate_assessments(token, application_id))

    async def submit(self, token, application_id, assessment_id, body):
        return success_response(await self.service.submit(token, application_id, assessment_id, body), "Assessment answers submitted")

    async def my_result(self, token, application_id, assessment_id):
        return success_response(await self.service.my_result(token, application_id, assessment_id))
