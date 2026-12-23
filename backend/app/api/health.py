"""Unversioned health routes; controllers own the response mapping."""
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.controllers.health_controller import HealthController
from app.services.health_service import HealthService


router = APIRouter()


def get_controller() -> HealthController:
    return HealthController(HealthService())


Control = Annotated[HealthController, Depends(get_controller)]


@router.get("/", tags=["System"])
async def root(control: Control):
    return control.root()


@router.get("/health/live", tags=["Health"])
async def liveness(control: Control):
    return control.liveness()


@router.get("/health/database", tags=["Health"])
async def database_health(control: Control):
    return await control.database()


@router.get("/health/redis", tags=["Health"])
async def redis_health(control: Control):
    return await control.redis()


@router.get("/health/ready", tags=["Health"])
async def readiness(request: Request, control: Control):
    return await control.readiness(bool(getattr(request.app.state, "ready", False)))
