"""Private platform-admin RAG knowledge endpoints."""
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.agents.knowledge_assistant.schemas import (
    KnowledgeAnswer, KnowledgeCreate, KnowledgeDocument, KnowledgeQuestion,
)
from app.controllers.knowledge_controller import KnowledgeController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/platform/knowledge", tags=["Platform Knowledge Assistant"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def controller(db: MongoDBDependency):
    return KnowledgeController(KnowledgeService(db))

Token = Annotated[str, Depends(token)]
Control = Annotated[KnowledgeController, Depends(controller)]

@router.post("", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[KnowledgeDocument])
async def create_knowledge(body: KnowledgeCreate, token: Token, control: Control):
    return await control.create(token, body)

@router.post("/ask", response_model=SuccessResponse[KnowledgeAnswer])
async def ask_knowledge(body: KnowledgeQuestion, token: Token, control: Control):
    return await control.ask(token, body)

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge(document_id: str, token: Token, control: Control):
    if not ObjectId.is_valid(document_id):
        raise BadRequestException("Invalid knowledge document identifier")
    await control.delete(token, ObjectId(document_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
