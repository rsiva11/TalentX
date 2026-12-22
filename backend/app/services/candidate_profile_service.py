"""Self-service candidate profiles, independent of tenant membership."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import (
    BadRequestException, ConflictException, ForbiddenException,
    NotFoundException, UnauthorizedException,
)
from app.repositories.candidate_repository import CandidateRepository
from app.repositories.user_repository import UserRepository
from app.schemas.candidate_schema import (
    CandidateProfileCreate, CandidateProfileResponse, CandidateProfileUpdate,
)
from app.security.jwt_manager import decode_access_token


class CandidateProfileService:
    def __init__(self, database: AsyncDatabase):
        self.users = UserRepository(database)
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
        document = await self.profiles.update(owner, fields)
        if document is None:
            raise NotFoundException("Candidate profile not found")
        return CandidateProfileResponse.model_validate(document)

    async def delete(self, token: str) -> None:
        if not await self.profiles.delete(await self._owner(token)):
            raise NotFoundException("Candidate profile not found")
