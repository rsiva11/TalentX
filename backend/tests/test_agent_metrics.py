import asyncio
import unittest
from app.observability.agent_metrics import agent_snapshot, monitor_agent

class AgentMetricsTests(unittest.IsolatedAsyncioTestCase):
    def read(self):
        return next(v for v in agent_snapshot() if v["name"] == "career_coach")

    async def test_success_failure_and_cancellation(self):
        before = self.read()
        @monitor_agent("career_coach")
        def success():
            return 42
        @monitor_agent("career_coach")
        async def fail():
            raise ValueError("private")
        @monitor_agent("career_coach")
        async def cancel():
            raise asyncio.CancelledError()
        self.assertEqual(success(), 42)
        with self.assertRaises(ValueError):
            await fail()
        with self.assertRaises(asyncio.CancelledError):
            await cancel()
        after = self.read()
        for key, increment in [("started", 3), ("succeeded", 1), ("failed", 1), ("cancelled", 1), ("active", 0)]:
            self.assertEqual(after[key], before[key] + increment)
        self.assertEqual(len(agent_snapshot()), 12)
