"""Generation orchestration: router -> retries -> per-process executor -> provider.

The gateway is an internal library. Authorization, recruitment guardrails,
PII redaction and human approval must be enforced by calling domain services.
"""
import asyncio
from dataclasses import replace
from time import perf_counter
from typing import TypeVar

from pydantic import BaseModel

from app.guardrails.guardrail_engine import enforce_input_guardrails
from app.guardrails.input.prompt_injection_guard import reject_role_markers
from app.guardrails.output.text_guard import sanitize_generated_text
from app.guardrails.output.pii_output_guard import require_minimized_output
from app.inference.contracts import Complexity, GenerationResult, InferenceUnavailable, InvalidModelOutput
from app.inference.fallback_manager import fallback_for
from app.inference.model_router import ModelRouter
from app.inference.providers.phi_provider import PhiProvider
from app.inference.providers.smollm_provider import SmolLMProvider
from app.inference.quality.output_validator import json_instruction, parse_json_response
from app.inference.quality.retry_policy import backoff, is_memory_exhaustion

from app.observability.runtime_metrics import record_inference

T = TypeVar("T", bound=BaseModel)


class InferenceGateway:
    def __init__(self, manager, providers: dict | None = None):
        self.manager = manager
        self.router = ModelRouter()
        self.providers = providers if providers is not None else {
            "smollm": SmolLMProvider(manager.loader),
            "phi": PhiProvider(manager.loader),
        }

    async def generate(
        self, prompt: str, *, complexity: Complexity | None = None,
        max_new_tokens: int | None = None,
    ) -> GenerationResult:
        try:
            result = await self._generate(prompt, complexity=complexity, max_new_tokens=max_new_tokens)
            require_minimized_output(result.text)
        except Exception:
            record_inference(outcome="failed")
            raise
        record_inference(result)
        return result

    async def _generate(
        self, prompt: str, *, complexity: Complexity | None = None,
        max_new_tokens: int | None = None,
    ) -> GenerationResult:
        enforce_input_guardrails(prompt, max_chars=self.manager.settings.inference_max_input_chars)
        reject_role_markers(prompt)
        initial = self.router.select(prompt, complexity=complexity)
        # Do not load Phi after SmolLM fails on a low-RAM GGUF host.
        # Switching models requires unloading the previous model under a lock,
        # but cross-model failover on a laptop still risks memory pressure.
        gguf = getattr(
            self.manager.settings, "inference_runtime", "transformers"
        ) in ("gguf", "ollama")
        secondary = fallback_for(
            initial,
            enabled=self.manager.settings.inference_fallback_enabled and not gguf,
        )
        choices = [initial] + ([secondary] if secondary else [])
        started = perf_counter()
        attempts = 0
        errors: list[str] = []
        retries = 0 if gguf else self.manager.settings.inference_max_retries
        for key in choices:
            for index in range(retries + 1):
                attempts += 1
                try:
                    output = await self.manager.policy.run(
                        lambda: self.providers[key].generate(
                            prompt, max_new_tokens=max_new_tokens,
                        )
                    )
                    return replace(
                        output, text=sanitize_generated_text(output.text),
                        latency_seconds=perf_counter() - started,
                        attempts=attempts, used_fallback=(key != initial),
                    )
                except ValueError:
                    raise
                except asyncio.CancelledError:
                    raise
                except (asyncio.TimeoutError, MemoryError, RuntimeError, OSError, ImportError) as exc:
                    # The executor cannot cancel a running CPU/GPU thread.
                    # Starting fallback after a timeout can load BOTH large
                    # models simultaneously, exhausting RAM on laptops.
                    if isinstance(exc, asyncio.TimeoutError):
                        raise InferenceUnavailable(
                            "Model timed out; no retries or fallback while work may still be running"
                        ) from exc
                    if is_memory_exhaustion(exc):
                        raise InferenceUnavailable(
                            "Model exhausted available memory; retries and fallback suppressed"
                        ) from exc
                    if gguf and isinstance(exc, InferenceUnavailable):
                        # Missing checkpoint, missing wheel or unsafe RAM is not transient.
                        raise
                    errors.append(type(exc).__name__)
                    if index < retries:
                        await backoff(index + 1)
        raise InferenceUnavailable(
            "Local inference unavailable on all configured models: " + ", ".join(errors)
        )

    async def generate_json(
        self, prompt: str, schema: type[T], *,
        complexity: Complexity | None = None,
    ) -> tuple[T, GenerationResult]:
        try:
            enforce_input_guardrails(prompt, max_chars=self.manager.settings.inference_max_input_chars)
            constrained = prompt + "\n\n" + json_instruction(schema)
            result = await self._generate(constrained, complexity=complexity)
            parsed = parse_json_response(result.text, schema)
            require_minimized_output(parsed.model_dump(mode="json"))
        except Exception:
            record_inference(outcome="failed")
            raise
        record_inference(result)
        return parsed, result
