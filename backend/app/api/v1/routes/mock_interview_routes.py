"""Candidate-only multi-turn voice mock interview endpoints."""
from app.api.v1.controller_dependencies import provide_mock_interview_controller as controller
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends, File, UploadFile, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.interview_assistant.schemas import (
    MockInterviewStart, MockInterviewAnswer, MockInterviewSession,
)
from app.agents.interview_assistant.practice_feedback import PracticeFeedback
from app.controllers.mock_interview_controller import MockInterviewController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/candidates/mock-interviews", tags=["Candidate Voice Mock Interviews"])
bearer = HTTPBearer(auto_error=False)

def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


Token = Annotated[str, Depends(access)]
Control = Annotated[MockInterviewController, Depends(controller)]

@router.post("", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[MockInterviewSession])
async def start_mock_interview(body: MockInterviewStart, token: Token, control: Control):
    return await control.start(token, body)

@router.get("/{session_id}", response_model=SuccessResponse[MockInterviewSession])
async def get_mock_interview(session_id: str, token: Token, control: Control):
    return await control.get(token, oid(session_id))

@router.get("/{session_id}/feedback", response_model=SuccessResponse[PracticeFeedback])
async def get_practice_feedback(session_id: str, token: Token, control: Control):
    return await control.feedback(token, oid(session_id))

@router.get("/{session_id}/question/audio")
async def hear_question(session_id: str, token: Token, control: Control):
    wave_data = await control.speak(token, oid(session_id))
    return Response(content=wave_data, media_type="audio/wav",
                    headers={"Cache-Control": "no-store"})

@router.post("/{session_id}/answer",
             response_model=SuccessResponse[MockInterviewSession])
async def submit_text_answer(session_id: str, body: MockInterviewAnswer,
                             token: Token, control: Control):
    return await control.answer(token, oid(session_id), body.answer)

@router.post("/{session_id}/answer/audio",
             response_model=SuccessResponse[MockInterviewSession])
async def submit_spoken_answer(session_id: str, token: Token, control: Control,
                               file: UploadFile = File(...)):
    audio = await file.read(15 * 1024 * 1024 + 1)
    return await control.audio_answer(token, oid(session_id), audio, file.filename or "")

@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mock_interview(session_id: str, token: Token, control: Control):
    await control.delete(token, oid(session_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
