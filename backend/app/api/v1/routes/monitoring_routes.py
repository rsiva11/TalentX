from typing import Annotated
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.api.v1.controller_dependencies import provide_monitoring_controller
from app.controllers.monitoring_controller import MonitoringController
from app.core.exceptions import UnauthorizedException
from app.schemas.monitoring_schema import MonitoringSnapshot, HistoricalSnapshot
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/platform/monitoring", tags=["Platform Monitoring"])
bearer = HTTPBearer(auto_error=False)

@router.get("/runtime", response_model=SuccessResponse[MonitoringSnapshot])
async def runtime_snapshot(
    control: Annotated[MonitoringController, Depends(provide_monitoring_controller)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials is None:
        raise UnauthorizedException()
    return await control.get(credentials.credentials)


@router.get("/history", response_model=SuccessResponse[list[HistoricalSnapshot]])
async def history(
    control: Annotated[MonitoringController, Depends(provide_monitoring_controller)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    hours: int = Query(24, ge=1, le=168),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=10000),
):
    if credentials is None:
        raise UnauthorizedException()
    return await control.history(credentials.credentials, hours, limit, offset)
