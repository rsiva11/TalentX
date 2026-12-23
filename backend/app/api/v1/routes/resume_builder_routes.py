"""Candidate builder template selection, draft management and PDF/DOCX exports."""
from typing import Annotated 
from urllib.parse import quote

from bson import ObjectId
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.schemas.resume_builder_schema import ResumeDraftResponse, ResumeDraftSave, ResumeTemplateResponse, TemplateId
from app.controllers.resume_builder_controller import ResumeBuilderController
from app.services.resume_builder_service import ResumeBuilderService
from app.utils.responses import success_response

router = APIRouter(prefix="/candidates/resume-builder", tags=["Resume Builder"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(token)]

def get_controller(db: MongoDBDependency) -> ResumeBuilderController:
    return ResumeBuilderController(ResumeBuilderService(db))


Control = Annotated[ResumeBuilderController, Depends(get_controller)]



def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/templates", response_model=SuccessResponse[list[ResumeTemplateResponse]])
async def templates(access: Token, control: Control):
    return success_response(await control.templates(access))


@router.get("/templates/{template_id}/download")
async def download_template(template_id: TemplateId, access: Token, control: Control,
                            format: str = Query(default="docx", pattern="^(pdf|docx)$")):
    data, mime, filename = await control.download_template(access, template_id, format)
    return Response(content=data, media_type=mime, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
    })


@router.post("/drafts", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[ResumeDraftResponse])
async def create_draft(body: ResumeDraftSave, access: Token, control: Control):
    return success_response(await control.save(access, body), "Resume draft created")


@router.get("/drafts", response_model=SuccessResponse[list[ResumeDraftResponse]])
async def list_drafts(access: Token, control: Control):
    return success_response(await control.list(access))


@router.get("/drafts/{draft_id}", response_model=SuccessResponse[ResumeDraftResponse])
async def get_draft(draft_id: str, access: Token, control: Control):
    return success_response(await control.get(access, oid(draft_id)))


@router.put("/drafts/{draft_id}", response_model=SuccessResponse[ResumeDraftResponse])
async def update_draft(draft_id: str, body: ResumeDraftSave, access: Token, control: Control):
    return success_response(await control.save(access, body, oid(draft_id)),
                            "Resume draft saved")


@router.get("/drafts/{draft_id}/download")
async def download_draft(draft_id: str, access: Token, control: Control,
                         format: str = Query(default="pdf", pattern="^(pdf|docx)$")):
    data, mime, filename = await control.export(access, oid(draft_id), format)
    return Response(content=data, media_type=mime, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store",
    })
