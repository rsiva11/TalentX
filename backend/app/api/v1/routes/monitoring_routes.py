from typing import Annotated
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.api.v1.controller_dependencies import provide_monitoring_controller
from app.controllers.monitoring_controller import MonitoringController
from app.core.exceptions import UnauthorizedException
from app.schemas.monitoring_schema import MonitoringSnapshot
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
