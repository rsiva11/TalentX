"""Career plan presentation boundary."""
from app.utils.responses import success_response


class CareerCoachController:
    def __init__(self, service):
        self.service = service

    async def plan(self, token, resume_id, job_id):
        return success_response(
            await self.service.plan(token, resume_id, job_id),
            "Candidate career development plan",
        )
