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


from app.schemas.candidate_schema import CandidateProfileCreate, CandidateProfileUpdate
from app.services.candidate_profile_service import CandidateProfileService


class CandidateProfileController:
    def __init__(self, service: CandidateProfileService):
        self.service = service

    async def create(self, token: str, body: CandidateProfileCreate):
        return success_response(await self.service.create(token, body), "Candidate profile created")

    async def get(self, token: str):
        return success_response(await self.service.get(token))

    async def update(self, token: str, body: CandidateProfileUpdate):
        return success_response(await self.service.update(token, body), "Candidate profile updated")

    async def delete(self, token: str):
        await self.service.delete(token)

    async def upload_picture(self, token: str, file):
        return success_response(await self.service.upload_picture(token, file), "Profile picture updated")

    async def get_picture(self, token: str):
        return await self.service.get_picture(token)

    async def delete_picture(self, token: str):
        await self.service.delete_picture(token)
