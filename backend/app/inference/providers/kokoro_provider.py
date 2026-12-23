"""Piper offline text-to-speech (the historical filename is kept for compatibility)."""
import io
import wave


class PiperProvider:
    def __init__(self, loader):
        self.loader = loader

    def synthesize(self, text: str) -> bytes:
        if not text.strip() or len(text) > 4000:
            raise ValueError("TTS input must contain 1-4000 characters")
        voice = self.loader.load("piper")
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            voice.synthesize_wav(text, wav)
        return buffer.getvalue()
