"""No external services; check fixed event schema and secret exclusion."""
import json
import unittest
from uuid import uuid4

from app.guardrails.exceptions import InputGuardrailViolation
from app.inference.contracts import InvalidModelOutput
from app.observability.guardrail_metrics import (
    SecurityEvent, record_security_event, request_correlation,
)


class SecurityLoggingTests(unittest.TestCase):
    def test_no_raw_exception_content(self):
        secret = "candidate@example.com secret-token"
        with self.assertLogs("talentx.security", level="WARNING") as logs:
            InputGuardrailViolation(secret)
            InvalidModelOutput(secret)
        self.assertEqual(len(logs.records), 2)
        for record in logs.records:
            value = json.loads(record.getMessage())
            self.assertEqual(set(value), {"event", "timestamp", "outcome"})
            self.assertNotIn(secret, record.getMessage())

    def test_server_generated_correlation(self):
        identifier = uuid4()
        token = request_correlation.set(identifier)
        try:
            with self.assertLogs("talentx.security", level="WARNING") as logs:
                record_security_event(SecurityEvent.ACCESS_DENIED)
            self.assertEqual(json.loads(logs.records[0].getMessage())["request_id"], identifier.hex)
        finally:
            request_correlation.reset(token)

    def test_arbitrary_event_ignored(self):
        with self.assertNoLogs("talentx.security", level="WARNING"):
            record_security_event("untrusted secret")
