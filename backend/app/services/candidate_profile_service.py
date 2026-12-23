"""Self-service candidate profiles, independent of tenant membership.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import (
    BadRequestException, ConflictException, ForbiddenException,
    NotFoundException, UnauthorizedException,
)
from app.repositories.candidate_repository import CandidateRepository
from app.services.candidate_picture_service import CandidatePictureStore
from app.repositories.audit_repository import AuditRepository, AuditEvent
from fastapi import UploadFile
from app.repositories.user_repository import UserRepository
from app.schemas.candidate_schema import (
    CandidateProfileCreate, CandidateProfileResponse, CandidateProfileUpdate,
)
from app.security.jwt_manager import decode_access_token


class CandidateProfileService:
    def __init__(self, database: AsyncDatabase):
        self.users = UserRepository(database)
        self.pictures = CandidatePictureStore(database)
        self.audit = AuditRepository(database)
        self.profiles = CandidateRepository(database)

    async def _owner(self, token: str) -> ObjectId:
        owner = decode_access_token(token)
        user = await self.users.by_id(owner)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException()
        if user.get("account_type") != "candidate" or user.get("email_verified") is not True:
            raise ForbiddenException()
        return owner

    async def create(self, token: str, body: CandidateProfileCreate) -> CandidateProfileResponse:
        owner = await self._owner(token)
        try:
            document = await self.profiles.create(owner, body.model_dump())
        except DuplicateKeyError:
            raise ConflictException("Candidate profile already exists") from None
        return CandidateProfileResponse.model_validate(document)

    async def get(self, token: str) -> CandidateProfileResponse:
        document = await self.profiles.get(await self._owner(token))
        if document is None:
            raise NotFoundException("Candidate profile not found")
        return CandidateProfileResponse.model_validate(document)

    async def update(self, token: str, body: CandidateProfileUpdate) -> CandidateProfileResponse:
        owner = await self._owner(token)
        fields = body.model_dump(exclude_unset=True)
        if not fields:
            raise BadRequestException("No profile fields supplied")
        if any(value is None for value in fields.values()):
            raise BadRequestException("Profile fields cannot be null")
        document = await self.profiles.update(owner, fields)
        if document is None:
            raise NotFoundException("Candidate profile not found")
        return CandidateProfileResponse.model_validate(document)

    async def delete(self, token: str) -> None:
        owner = await self._owner(token)
        profile = await self.profiles.get(owner)
        if profile is None or not await self.profiles.delete(owner):
            raise NotFoundException("Candidate profile not found")
        if profile.get("profile_picture_id"):
            await self.pictures.delete(profile["profile_picture_id"])

    async def upload_picture(self, token: str, file: UploadFile) -> CandidateProfileResponse:
        owner = await self._owner(token)
        if await self.profiles.get(owner) is None:
            raise NotFoundException("Create a candidate profile before uploading a picture")
        file_id = await self.pictures.upload(owner, file)
        try:
            previous = await self.profiles.set_picture(owner, file_id)
        except BaseException:
            await self.pictures.delete(file_id)
            raise
        if previous is None:
            await self.pictures.delete(file_id)
            raise NotFoundException("Candidate profile not found")
        if previous.get("profile_picture_id"):
            await self.pictures.delete(previous["profile_picture_id"])
        await self.audit.record(AuditEvent.CANDIDATE_PICTURE_UPDATED, actor_id=owner, target_id=owner)
        return CandidateProfileResponse.model_validate(await self.profiles.get(owner))

    async def get_picture(self, token: str) -> tuple[bytes, str]:
        owner = await self._owner(token)
        profile = await self.profiles.get(owner)
        if not profile or not profile.get("profile_picture_id"):
            raise NotFoundException("Candidate profile picture not found")
        return await self.pictures.download(owner, profile["profile_picture_id"])

    async def delete_picture(self, token: str) -> None:
        owner = await self._owner(token)
        profile = await self.profiles.clear_picture(owner)
        if profile is None:
            raise NotFoundException("Candidate profile picture not found")
        await self.pictures.delete(profile["profile_picture_id"])
        await self.audit.record(AuditEvent.CANDIDATE_PICTURE_DELETED, actor_id=owner, target_id=owner)

