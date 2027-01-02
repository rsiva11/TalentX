from app.services.monitoring_service import MonitoringService
from app.utils.responses import success_response

class MonitoringController:
    def __init__(self, service: MonitoringService):
        self.service = service

    async def get(self, token):
        return success_response(await self.service.get(token))
