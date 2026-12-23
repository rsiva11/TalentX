"""Local Whisper Base speech recognition; run through inference service limits."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.inference.contracts import InferenceUnavailable

ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"}


class WhisperProvider:
    def __init__(self, loader):
        self.loader = loader

    def transcribe(self, audio: bytes, filename: str) -> str:
        if not audio or len(audio) > 15 * 1024 * 1024:
            raise ValueError("Audio input must be 1 byte to 15 MB")
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError("Unsupported audio format")
        # ffmpeg executable is required by openai-whisper.
        with NamedTemporaryFile(suffix=suffix) as handle:
            handle.write(audio)
            handle.flush()
            model = self.loader.load("whisper")
            result = model.transcribe(handle.name, fp16=self.loader._device() == "cuda")
        text = result.get("text", "").strip()
        if not text:
            raise InferenceUnavailable("Speech was not recognized")
        return text
