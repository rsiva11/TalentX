"""Offline Piper smoke checks without model weights or phonemizer dependencies."""
import importlib.util
import io
import unittest
import wave
from pathlib import Path
from unittest.mock import patch


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakePiper:
    def synthesize(self, text):
        assert text.strip()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(b"\x00\x00" * 16000)
        return buf.getvalue()


class PiperSmokeTests(unittest.TestCase):
    def test_real_wav_contract(self):
        module = load_script(Path(__file__).resolve().parents[1] / "scripts" / "check_piper.py")
        payload, metrics = module.verify_piper(FakePiper(), "Welcome to recruitment testing")
        self.assertTrue(payload.startswith(b"RIFF"))
        self.assertEqual(metrics["sample_rate_hz"], 16000)
        self.assertEqual(metrics["channels"], 1)
        self.assertEqual(metrics["duration_seconds"], 1.0)

    def test_download_allowlist_contains_model_and_config(self):
        module = load_script(Path(__file__).resolve().parents[1] / "scripts" / "download_piper_voice.py")
        self.assertEqual(module.VOICE_REPOSITORY, "rhasspy/piper-voices")
        self.assertEqual(module.VOICE_FILES, ("en_US-lessac-medium.onnx", "en_US-lessac-medium.onnx.json"))
        self.assertEqual(module.VOICE_SUBFOLDER, "en/en_US/lessac/medium")


if __name__ == "__main__":
    unittest.main()
