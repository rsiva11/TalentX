"""Admin-only local model smoke checks, never public candidate-facing AI decisions."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.inference_controller import InferenceController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.inference_schema import (
    GenerationOutput, GenerationRequest, JSONExampleOutput, JSONExampleRequest,
    ModelCatalogItem, TranscriptionOutput, VoiceRequest,
)
from app.schemas.response import SuccessResponse
from app.services.inference_service import InferenceService
from app.utils.responses import success_response

router = APIRouter(prefix="/platform/inference", tags=["Inference Diagnostics (Admin Only)"])
bearer = HTTPBearer(auto_error=False)


def get_controller(db: MongoDBDependency) -> InferenceController:
    return InferenceController(InferenceService(db))


Control = Annotated[InferenceController, Depends(get_controller)]


def auth(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(auth)]


@router.get("/models", response_model=SuccessResponse[list[ModelCatalogItem]])
async def models(control: Control, token: Token):
    return success_response(await control.models(token))


@router.post("/generate", response_model=SuccessResponse[GenerationOutput])
async def generate(body: GenerationRequest, control: Control, token: Token):
    return success_response(await control.generate(token, body))


@router.post("/json", response_model=SuccessResponse[JSONExampleOutput])
async def structured(body: JSONExampleRequest, control: Control, token: Token):
    return success_response(await control.structured(token, body))


@router.post("/transcribe", response_model=SuccessResponse[TranscriptionOutput])
async def transcribe(control: Control, token: Token, file: UploadFile = File(...)):
    # Reject oversized uploads before decoding / loading a speech model.
    content = await file.read(15 * 1024 * 1024 + 1)
    if not content or len(content) > 15 * 1024 * 1024:
        raise BadRequestException("Audio is empty or exceeds 15 MB")
    return success_response(TranscriptionOutput(
        text=await control.transcribe(token, content, file.filename or ""),
    ))


@router.post("/speak")
async def speak(body: VoiceRequest, control: Control, token: Token):
    return Response(content=await control.synthesize(token, body.text), media_type="audio/wav")
