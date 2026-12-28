"""Candidate-owned resume upload, list, download and delete endpoints."""
from typing import Annotated
from urllib.parse import quote
 
from bson import ObjectId
from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.resume_processing.schemas import ResumeProfile\nfrom app.controllers.resume_controller import ResumeController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.schemas.resume_schema import ResumeListResponse, ResumeResponse
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/candidates/resumes", tags=["Candidate Resumes"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(access)]


def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def controller(db: MongoDBDependency) -> ResumeController:
    return ResumeController(ResumeService(db))


Controller = Annotated[ResumeController, Depends(controller)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ResumeResponse])
async def upload_resume(token: Token, control: Controller, file: UploadFile = File(...)):
    return await control.upload(token, file)


@router.get("", response_model=SuccessResponse[ResumeListResponse])
async def list_resumes(token: Token, control: Controller,
                       limit: int = Query(default=20, ge=1, le=100),
                       offset: int = Query(default=0, ge=0, le=10000)):
    return await control.list(token, limit, offset)


@router.get("/{resume_id}", response_model=SuccessResponse[ResumeResponse])
async def get_resume(resume_id: str, token: Token, control: Controller):
    return await control.get(token, oid(resume_id))


@router.get("/{resume_id}/download")
async def download_resume(resume_id: str, token: Token, control: Controller):
    data, media_type, filename = await control.download(token, oid(resume_id))
    return Response(
        content=data, media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(resume_id: str, token: Token, control: Controller):
    await control.delete(token, oid(resume_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{resume_id}/process", response_model=SuccessResponse[ResumeProfile])
async def process_resume(resume_id: str, token: Token, control: Controller):
    """Candidate-authenticated, explicit opt-in LLM processing and private indexing."""
    return await control.process(token, oid(resume_id))
