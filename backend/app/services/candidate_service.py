"""Candidate onboarding: email OTP before account activation.""" 
from datetime import datetime, timezone

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError
from redis.asyncio import Redis

from app.core.exceptions import ConflictException
from app.database.collections import CollectionName
from app.schemas.candidate_schema import (
    CandidateActivationStatus, CandidateRegistrationRequest,
    CandidateRegistrationStatus, CandidateVerifyOTPRequest,
)
from app.security.password_manager import hash_password
from app.services.email_service import send_candidate_otp
from app.services.otp_service import OTPService


class CandidateService:
    def __init__(self, database: AsyncDatabase, redis: Redis):
        self.users = database[CollectionName.USERS.value]
        self.otp = OTPService(redis)

    async def register(self, request: CandidateRegistrationRequest) -> CandidateRegistrationStatus:
        email = str(request.email).strip().lower()
        if await self.users.find_one({"email": email}, projection={"_id": 1}):
            # Uniform public response; do not disclose existing accounts.
            return CandidateRegistrationStatus()
        password_hash = hash_password(request.password)
        code = await self.otp.issue(email, password_hash=password_hash, full_name=request.full_name)
        try:
            await send_candidate_otp(email, code)
        except BaseException:
            await self.otp.invalidate(email)
            raise
        return CandidateRegistrationStatus()

    async def verify(self, request: CandidateVerifyOTPRequest) -> CandidateActivationStatus:
        email = str(request.email).strip().lower()
        pending = await self.otp.verify(email, request.otp)
        now = datetime.now(timezone.utc)
        try:
            await self.users.insert_one({
                "email": email,
                "full_name": pending["full_name"],
                "password_hash": pending["password_hash"],
                "account_type": "candidate",
                "email_verified": True,
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            })
        except DuplicateKeyError:
            raise ConflictException("Account already registered") from None
        return CandidateActivationStatus()
