"""Focused offline output validation; no model or database required."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from pydantic import BaseModel, ConfigDict

from app.guardrails.output.text_guard import sanitize_generated_text
from app.inference.contracts import GenerationResult, InvalidModelOutput
from app.inference.gateway import InferenceGateway
from app.inference.quality.output_validator import parse_json_response


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quote: str
    score: float = 0.5


class OutputTests(unittest.IsolatedAsyncioTestCase):
    def test_preserves_valid_evidence(self):
        quote = "  தமிழ் / Python C++ / x < 10 / 👩‍💻  "
        result = parse_json_response(json.dumps({"quote": quote}), Output)
        self.assertEqual(result.quote, quote)
        self.assertEqual(sanitize_generated_text("  Python developer  "), "Python developer")

    def test_rejects_ambiguous_or_unsafe_json(self):
        for raw in ('{"quote":"a","quote":"b"}', '{"quote":"a","score":NaN}',
                    '{"quote":"a","score":1e999}', '{"quote":"a","extra":true}',
                    r'{"quote":"\u0000"}', r'{"quote":"\u003cscript\u003e"}',
                    '{"quote":"&lt;iframe&gt;"}', '{"quote":"<|im_start|>"}',
                    '{"quote":' + '['*30 + '0' + ']'*30 + '}'):
            with self.subTest(raw=raw), self.assertRaises(InvalidModelOutput):
                parse_json_response(raw, Output)

    def test_plain_text_rejects_unsafe_output(self):
        for value in (" ", "\u200b", "a\x00b", "a\u202eb", "<script>alert(1)</script>",
                      '<img src=x onerror="alert(1)">', "javascript:alert(1)", "x"*131073):
            with self.assertRaises(InvalidModelOutput):
                sanitize_generated_text(value)

    async def test_gateway_rejects_without_retry_or_fallback(self):
        output = GenerationResult(text="<script>bad</script>", model_key="smollm",
                                  model_id="local", prompt_tokens=2, completion_tokens=3,
                                  latency_seconds=0, attempts=1)
        manager = SimpleNamespace(settings=SimpleNamespace(
            inference_max_input_chars=12000, inference_runtime="transformers",
            inference_fallback_enabled=True, inference_max_retries=2),
            policy=SimpleNamespace(run=AsyncMock(return_value=output)))
        gateway = InferenceGateway(manager, providers={})
        gateway.router = Mock()
        gateway.router.select.return_value = "smollm"
        with self.assertRaises(InvalidModelOutput):
            await gateway.generate("valid prompt")
        manager.policy.run.assert_awaited_once()
