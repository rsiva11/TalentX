"""Candidate registration and email verification routes."""
from typing import Annotated
 
from fastapi import APIRouter, Depends, status

from app.controllers.candidate_controller import CandidateController
from app.dependencies import MongoDBDependency, RedisDependency
from app.schemas.candidate_schema import (
    CandidateActivationStatus, CandidateRegistrationRequest,
    CandidateRegistrationStatus, CandidateVerifyOTPRequest,
)
from app.schemas.response import SuccessResponse
from app.services.candidate_service import CandidateService

router = APIRouter(prefix="/candidates", tags=["Candidate Registration"])


def get_candidate_controller(db: MongoDBDependency, redis: RedisDependency) -> CandidateController:
    return CandidateController(CandidateService(db, redis))


CandidateControllerDependency = Annotated[CandidateController, Depends(get_candidate_controller)]


@router.post(
    "/register", status_code=status.HTTP_202_ACCEPTED,
    response_model=SuccessResponse[CandidateRegistrationStatus],
)
async def register(request: CandidateRegistrationRequest, controller: CandidateControllerDependency):
    return await controller.register(request)


@router.post(
    "/verify-email", response_model=SuccessResponse[CandidateActivationStatus],
)
async def verify_email(request: CandidateVerifyOTPRequest, controller: CandidateControllerDependency):
    return await controller.verify(request)


from fastapi import Response, File, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.exceptions import UnauthorizedException
from app.controllers.candidate_controller import CandidateProfileController
from app.schemas.candidate_schema import (
    CandidateProfileCreate, CandidateProfileResponse, CandidateProfileUpdate,
)
from app.services.candidate_profile_service import CandidateProfileService

profile_bearer = HTTPBearer(auto_error=False)
ProfileCredential = Annotated[HTTPAuthorizationCredentials | None, Depends(profile_bearer)]


def profile_token(credentials: ProfileCredential) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


ProfileToken = Annotated[str, Depends(profile_token)]


def get_profile_controller(db: MongoDBDependency) -> CandidateProfileController:
    return CandidateProfileController(CandidateProfileService(db))


ProfileController = Annotated[CandidateProfileController, Depends(get_profile_controller)]


@router.post("/profile", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[CandidateProfileResponse])
async def create_profile(body: CandidateProfileCreate, token: ProfileToken, controller: ProfileController):
    return await controller.create(token, body)


@router.get("/profile", response_model=SuccessResponse[CandidateProfileResponse])
async def get_profile(token: ProfileToken, controller: ProfileController):
    return await controller.get(token)


@router.patch("/profile", response_model=SuccessResponse[CandidateProfileResponse])
async def update_profile(body: CandidateProfileUpdate, token: ProfileToken, controller: ProfileController):
    return await controller.update(token, body)


@router.delete("/profile", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_profile(token: ProfileToken, controller: ProfileController):
    await controller.delete(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.put("/profile/picture", response_model=SuccessResponse[CandidateProfileResponse])
async def upload_profile_picture(token: ProfileToken, db: MongoDBDependency,
                                 file: UploadFile = File(...)):
    result = await CandidateProfileService(db).upload_picture(token, file)
    from app.utils.responses import success_response
    return success_response(result, "Profile picture updated")


@router.get("/profile/picture")
async def get_profile_picture(token: ProfileToken, db: MongoDBDependency):
    data, content_type = await CandidateProfileService(db).get_picture(token)
    return Response(content=data, media_type=content_type, headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.delete("/profile/picture", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile_picture(token: ProfileToken, db: MongoDBDependency):
    await CandidateProfileService(db).delete_picture(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

