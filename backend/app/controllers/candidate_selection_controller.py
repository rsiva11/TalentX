"""Candidate selection presentation boundary."""
from app.utils.responses import success_response


class CandidateSelectionController:
    def __init__(self, service):
        self.service = service

    async def preview(self, token, resume_id, job_id):
        result = await self.service.preview(token, resume_id, job_id)
        return success_response(result, "Advisory skill-match preview")

    async def advisory(self, token, resume_id, job_id):
        report = await self.service.advisory(token, resume_id, job_id)
        return success_response(report, "Private candidate advisory report")
