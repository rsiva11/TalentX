"""Admin-guarded diagnostics and shared internal local inference entry points."""
from dataclasses import asdict

from app.core.exceptions import BadRequestException, ServiceUnavailableException
from app.guardrails.input.prompt_injection_guard import inspect_untrusted_text
from app.guardrails.input.pii_input_guard import minimize_prompt_text
from app.inference.contracts import InferenceUnavailable, InvalidModelOutput
from app.inference.gateway import InferenceGateway
from app.inference.model_manager import get_model_manager
from app.inference.model_registry import model_registry
from app.inference.providers.whisper_provider import WhisperProvider
from app.inference.providers.piper_provider import PiperProvider
from app.schemas.inference_schema import (
    GenerationOutput, GenerationRequest, JSONExampleOutput, JSONExampleRequest,
    ModelCatalogItem,
)
from app.security.authorization import require_platform_admin


class InferenceService:
    def __init__(self, db, manager=None):
        self.db = db
        self.manager = manager or get_model_manager()

    async def _authorize(self, token: str) -> None:
        await require_platform_admin(self.db, token)

    async def catalog(self, token: str) -> list[ModelCatalogItem]:
        await self._authorize(token)
        loaded = set(self.manager.loader.cached_keys)
        return [
            ModelCatalogItem(key=spec.key, model_id=spec.model_id, kind=spec.kind, loaded=key in loaded)
            for key, spec in model_registry().items()
        ]

    async def generate(self, token: str, body: GenerationRequest) -> GenerationOutput:
        await self._authorize(token)
        try:
            inspect_untrusted_text(body.prompt)
            result = await InferenceGateway(self.manager).generate(
                minimize_prompt_text(body.prompt), complexity=body.complexity, max_new_tokens=body.max_new_tokens,
            )
            return GenerationOutput(**asdict(result))
        except (InferenceUnavailable, InvalidModelOutput, TimeoutError) as exc:
            raise ServiceUnavailableException("Local language models are unavailable") from exc
        except ValueError as exc:
            raise BadRequestException(str(exc)) from exc

    async def generate_json(self, token: str, body: JSONExampleRequest) -> JSONExampleOutput:
        await self._authorize(token)
        try:
            inspect_untrusted_text(body.prompt)
            output, _ = await InferenceGateway(self.manager).generate_json(
                minimize_prompt_text(body.prompt), JSONExampleOutput,
            )
            return output
        except (InferenceUnavailable, TimeoutError) as exc:
            raise ServiceUnavailableException("Local structured inference is unavailable") from exc
        except ValueError as exc:
            raise BadRequestException(str(exc)) from exc

    async def transcribe(self, token: str, audio: bytes, filename: str) -> str:
        await self._authorize(token)
        try:
            return await self.manager.policy.run(
                lambda: WhisperProvider(self.manager.loader).transcribe(audio, filename)
            )
        except (InferenceUnavailable, TimeoutError, RuntimeError, ImportError) as exc:
            raise ServiceUnavailableException("Whisper transcription is unavailable") from exc
        except ValueError as exc:
            raise BadRequestException(str(exc)) from exc

    async def synthesize(self, token: str, text: str) -> bytes:
        await self._authorize(token)
        try:
            return await self.manager.policy.run(
                lambda: PiperProvider(self.manager.loader).synthesize(text)
            )
        except (InferenceUnavailable, TimeoutError, RuntimeError, ImportError) as exc:
            raise ServiceUnavailableException("Piper speech synthesis is unavailable") from exc
        except ValueError as exc:
            raise BadRequestException(str(exc)) from exc
