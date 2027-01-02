"""Platform-authorized, process-local monitoring."""
from datetime import timezone
from app.observability.agent_metrics import agent_snapshot
from app.core.config import get_settings
from app.observability.runtime_metrics import snapshot
from app.schemas.monitoring_schema import MonitoringSnapshot, HistoricalSnapshot
from app.repositories.telemetry_repository import TelemetryRepository
from app.security.authorization import require_platform_admin

class MonitoringService:
    def __init__(self, db):
        self.db = db

    async def get(self, token):
        await require_platform_admin(self.db, token)
        settings = get_settings()
        return MonitoringSnapshot(**snapshot(), agents=agent_snapshot(), mcp_enabled=settings.mcp_enabled,
                                  mcp_email_enabled=settings.mcp_email_enabled)

    async def history(self, token, hours, limit, offset):
        await require_platform_admin(self.db, token)
        rows = await TelemetryRepository(self.db).history(hours, limit, offset)
        return [HistoricalSnapshot(worker=row["worker"],
            captured_at=row["captured_at"].replace(tzinfo=timezone.utc).isoformat(),
            runtime=row["runtime"], agents=row["agents"]) for row in rows]
