from app.schemas.response import SuccessResponse 
from app.schemas.system import SystemInfoResponse
from app.services.system_service import SystemService
from app.utils.responses import success_response


class SystemController:
    def __init__(self, service: SystemService):
        self.service = service

    def get_system_info(self) -> SuccessResponse[SystemInfoResponse]:
        result = self.service.get_system_info()
        data = SystemInfoResponse.model_validate(result)
        return success_response(data, "System information retrieved successfully")
