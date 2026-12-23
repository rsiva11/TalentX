from app.core.config import Settings 
from app.models.system import SystemInfo


class SystemService:

    def __init__(self, settings: Settings):
        self.settings = settings

    def get_system_info(self) -> SystemInfo:

        return SystemInfo(
            application=self.settings.app_name,
            version=self.settings.app_version,
            api_version="v1",
            status="running",
        )