"""Candidate-owned resume chatbot for ATS, building and upskilling."""
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.agents.resume_intelligence.schemas import ResumeChatRequest, ResumeChatResponse
from app.controllers.resume_intelligence_controller import ResumeIntelligenceController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.resume_intelligence_service import ResumeIntelligenceService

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

def controller(db: MongoDBDependency) -> ResumeIntelligenceController:
    return ResumeIntelligenceController(ResumeIntelligenceService(db))

@router.post("/resumes/{resume_id}/chat",
             response_model=SuccessResponse[ResumeChatResponse])
async def resume_chat(resume_id: str, body: ResumeChatRequest,
                      access: Annotated[str, Depends(token)],
                      control: Annotated[ResumeIntelligenceController, Depends(controller)]):
    return await control.chat(access, oid(resume_id), body)
