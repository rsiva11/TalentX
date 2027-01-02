import unittest
from unittest.mock import AsyncMock
from app.observability.telemetry_persistence import TelemetryPersistence

class TelemetryPersistenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_flush_uses_bounded_snapshot(self):
        persistence = TelemetryPersistence({"runtime_telemetry": None})
        persistence.repo.save = AsyncMock()
        await persistence.flush()
        args = persistence.repo.save.await_args.args
        self.assertEqual(args[0], persistence.worker)
        self.assertEqual(args[2]["scope"], "current_api_process")
        self.assertEqual(len(args[3]), 12)
