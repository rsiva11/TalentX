from fastapi import APIRouter, status

from app.dependencies import (
    SystemControllerDependency,
)
from app.schemas.system import SystemInfoResponse


router = APIRouter(
    prefix="/system",
    tags=["System"],
)


@router.get(
    "/info",
    response_model=SystemInfoResponse,
    status_code=status.HTTP_200_OK,
    summary="Get TalentX system information",
)
def get_system_info(
    controller: SystemControllerDependency,
) -> SystemInfoResponse:

    return controller.get_system_info()