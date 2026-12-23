"""Offline Whisper smoke checks, without weights or Windows audio devices."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch


class FakeWhisper:
    def transcribe(self, audio, filename):
        assert filename == "sample.wav"
        assert len(audio) > 0
        return "Welcome to Talent X recruitment testing."


class WhisperSmokeTests(unittest.TestCase):
    def test_smoke_uses_provider_contract_and_accepts_synthetic_audio(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "check_whisper.py"
        spec = importlib.util.spec_from_file_location("whisper_smoke", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        answer = module.verify_whisper(b"RIFF" + b"x" * 4096, provider=FakeWhisper())
        self.assertEqual(answer["model"], "Whisper Base")
        self.assertIn("recruitment", answer["transcription"].lower())
        self.assertGreaterEqual(answer["elapsed_seconds"], 0)

    def test_empty_or_unrecognized_audio_rejected(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "check_whisper.py"
        spec = importlib.util.spec_from_file_location("whisper_smoke_negative", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with self.assertRaises(ValueError):
            module.verify_whisper(b"", provider=FakeWhisper())
        class IncorrectWhisper:
            def transcribe(self, audio, filename):
                return "Silence"
        with self.assertRaises(AssertionError):
            module.verify_whisper(b"RIFFdata", provider=IncorrectWhisper())

    def test_windows_powershell_resolves_absolute_path_without_path_entry(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "check_whisper.py"
        spec = importlib.util.spec_from_file_location("whisper_smoke_path", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch.object(module.sys, "platform", "win32"), patch.object(
            module.Path, "is_file", return_value=True
        ), patch.dict(module.os.environ, {"WINDIR": r"C:\\Windows"}):
            resolved = module.locate_windows_powershell()
        from pathlib import PureWindowsPath
        self.assertEqual(
            tuple(part.lower() for part in PureWindowsPath(resolved).parts[-3:]),
            ("windowspowershell", "v1.0", "powershell.exe"),
        )

    def test_wav_path_passed_as_environment_variable_not_shell_interpolation(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "check_whisper.py"
        spec = importlib.util.spec_from_file_location("whisper_smoke_env", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        with TemporaryDirectory() as tmp:
            wav = Path(tmp) / "space & demo.wav"
            def fake_run(args, **kwargs):
                self.assertEqual(args[0], "C:/fake/powershell.exe")
                self.assertEqual(kwargs["env"]["TALENTX_SMOKE_WAV"], str(wav.resolve()))
                self.assertIn("$env:TALENTX_SMOKE_WAV", args[-1])
                wav.write_bytes(b"RIFF" + b"x" * 4096)
                return SimpleNamespace(returncode=0, stderr="")
            with patch.object(module, "locate_windows_powershell", return_value="C:/fake/powershell.exe"), patch.object(module.subprocess, "run", side_effect=fake_run):
                module.generate_windows_speech(wav)

    def test_does_not_use_piper_or_ollama(self):
        content = (Path(__file__).resolve().parents[1] / "scripts" /
                   "check_whisper.py").read_text(encoding="utf-8")
        self.assertIn("WhisperProvider(ModelLoader(settings))", content)
        self.assertIn("TemporaryDirectory(", content)
        self.assertNotIn("OllamaProvider(", content)
        self.assertNotIn("PiperVoice", content)


if __name__ == "__main__":
    unittest.main()
