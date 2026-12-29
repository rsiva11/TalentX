"""Candidate-owned resume chatbot for ATS, building and upskilling."""
from app.api.v1.controller_dependencies import provide_resume_intelligence_controller as controller
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.agents.resume_intelligence.schemas import ResumeChatRequest, ResumeChatResponse
from app.controllers.resume_intelligence_controller import ResumeIntelligenceController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/candidates/resume-intelligence", tags=["Resume Intelligence Chatbot"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.post("/resumes/{resume_id}/chat",
             response_model=SuccessResponse[ResumeChatResponse])
async def resume_chat(resume_id: str, body: ResumeChatRequest,
                      access: Annotated[str, Depends(token)],
                      control: Annotated[ResumeIntelligenceController, Depends(controller)]):
    return await control.chat(access, oid(resume_id), body)
