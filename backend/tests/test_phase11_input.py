"""Offline input checks; no MongoDB, model weights or external services."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from pydantic import BaseModel

from app.guardrails.exceptions import InputGuardrailViolation
from app.guardrails.guardrail_engine import enforce_input_guardrails
from app.inference.gateway import InferenceGateway


class Output(BaseModel):
    label: str


class InputGuardrailTests(unittest.TestCase):
    def test_valid_unicode_is_unchanged(self):
        for value in ("Python\tSQL\nReact", "தமிழ்", "हिन्दी", "👩‍💻", "  CV  "):
            self.assertEqual(enforce_input_guardrails(value, max_chars=100), value)

    def test_invalid_values(self):
        for value, code in ((None, "INPUT_TYPE"), (123, "INPUT_TYPE"),
                            (" ", "INPUT_EMPTY"), ("\u200b", "INPUT_EMPTY"),
                            ("a\x00b", "INPUT_INVALID_CHARACTER"),
                            ("a\x1bb", "INPUT_INVALID_CHARACTER"),
                            ("a\ud800b", "INPUT_INVALID_CHARACTER"),
                            ("a\u202eb", "INPUT_INVALID_CHARACTER"),
                            ("abcd", "INPUT_TOO_LONG")):
            with self.subTest(code=code), self.assertRaises(InputGuardrailViolation) as ctx:
                enforce_input_guardrails(value, max_chars=3)
            self.assertEqual(ctx.exception.code, code)

    def test_exact_boundary_and_bad_configuration(self):
        self.assertEqual(enforce_input_guardrails("abc", max_chars=3), "abc")
        for limit in (0, -1, True, 100001):
            with self.assertRaises(ValueError):
                enforce_input_guardrails("a", max_chars=limit)

    def test_error_does_not_echo_input(self):
        with self.assertRaises(InputGuardrailViolation) as ctx:
            enforce_input_guardrails("private candidate data\x00", max_chars=100)
        self.assertNotIn("private candidate", str(ctx.exception))


class GatewayInputTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_prompt_never_reaches_router_or_provider(self):
        manager = SimpleNamespace(settings=SimpleNamespace(inference_max_input_chars=100),
                                  policy=SimpleNamespace(run=AsyncMock()))
        gateway = InferenceGateway(manager, providers={})
        gateway.router = Mock()
        for prompt in ("", " ", "\x00", "x" * 101):
            with self.assertRaises(InputGuardrailViolation):
                await gateway.generate(prompt)
        for prompt in (" ", None, "\x00"):
            with self.assertRaises(InputGuardrailViolation):
                await gateway.generate_json(prompt, Output)
        gateway.router.select.assert_not_called()
        manager.policy.run.assert_not_awaited()

    async def test_json_schema_expansion_cannot_bypass_limit(self):
        manager = SimpleNamespace(settings=SimpleNamespace(inference_max_input_chars=10),
                                  policy=SimpleNamespace(run=AsyncMock()))
        gateway = InferenceGateway(manager, providers={})
        gateway.router = Mock()
        with self.assertRaises(InputGuardrailViolation):
            await gateway.generate_json("valid", Output)
        gateway.router.select.assert_not_called()
