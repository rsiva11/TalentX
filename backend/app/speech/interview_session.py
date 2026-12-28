"""Speech I/O reuses the exact existing local Whisper Base and Piper providers."""
from app.inference.model_manager import get_model_manager
from app.inference.providers.whisper_provider import WhisperProvider
from app.inference.providers.piper_provider import PiperProvider

async def transcribe_turn(audio: bytes, filename: str) -> str:
    manager = get_model_manager()
    return await manager.policy.run(
        lambda: WhisperProvider(manager.loader).transcribe(audio, filename)
    )

async def synthesize_question(question: str) -> bytes:
    manager = get_model_manager()
    return await manager.policy.run(
        lambda: PiperProvider(manager.loader).synthesize(question)
    )
