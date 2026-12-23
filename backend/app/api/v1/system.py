from fastapi import APIRouter, status 

from app.dependencies import SystemControllerDependency
from app.schemas.response import ErrorResponse, SuccessResponse
from app.schemas.system import SystemInfoResponse

router = APIRouter(prefix="/system", tags=["System"])


@router.get(
    "/info",
    response_model=SuccessResponse[SystemInfoResponse],
    status_code=status.HTTP_200_OK,
    summary="Get TalentX system information",
    responses={
        500: {"model": ErrorResponse, "description": "Internal server error"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
)
def get_system_info(controller: SystemControllerDependency) -> SuccessResponse[SystemInfoResponse]:
    return controller.get_system_info()
