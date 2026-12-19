from app.schemas.system import SystemInfoResponse
from app.services.system_service import SystemService


class SystemController:

    def __init__(self, service: SystemService):
        self.service = service

    def get_system_info(self) -> SystemInfoResponse:

        result = self.service.get_system_info()

        return SystemInfoResponse.model_validate(
            result
        )