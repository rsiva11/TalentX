import unittest
from app.observability.runtime_metrics import record_guardrail, record_mcp, snapshot

class RuntimeMetricsTests(unittest.TestCase):
    def test_counts_and_bounded_events(self):
        before = snapshot()["counts"].get("mcp:query_completed", 0)
        record_mcp("query_completed")
        self.assertEqual(snapshot()["counts"]["mcp:query_completed"], before + 1)
        for _ in range(110):
            record_guardrail("guardrail.input.rejected")
        self.assertEqual(len(snapshot()["recent_guardrails"]), 100)
        self.assertEqual(snapshot()["scope"], "current_api_process")
