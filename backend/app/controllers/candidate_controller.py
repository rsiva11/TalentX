"""Candidate registration transport controller."""
from app.schemas.candidate_schema import (
    CandidateActivationStatus, CandidateRegistrationRequest,
    CandidateRegistrationStatus, CandidateVerifyOTPRequest,
)
from app.schemas.response import SuccessResponse
from app.services.candidate_service import CandidateService
from app.utils.responses import success_response


class CandidateController:
    def __init__(self, service: CandidateService):
        self.service = service

    async def register(self, request: CandidateRegistrationRequest) -> SuccessResponse[CandidateRegistrationStatus]:
        return success_response(await self.service.register(request), "Verification requested")

    async def verify(self, request: CandidateVerifyOTPRequest) -> SuccessResponse[CandidateActivationStatus]:
        return success_response(await self.service.verify(request), "Candidate account activated")
