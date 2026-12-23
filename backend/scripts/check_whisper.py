"""Local Whisper Base speech-to-text smoke test with Windows synthetic speech.

Creates a temporary WAV through the built-in Windows System.Speech voice,
then calls TalentX's real WhisperProvider (which uses ffmpeg and Whisper Base).
No candidate audio, no Ollama LLM, no production database and no stored recording.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PHRASE = "Welcome to Talent X recruitment testing."


def locate_windows_powershell() -> str:
    """Prefer Windows PowerShell 5.1 for the built-in .NET System.Speech API.

    Some Python/uv environments replace PATH and omit the WindowsPowerShell
    directory even while the parent terminal remains a working shell.
    """
    if sys.platform != "win32":
        raise RuntimeError("Synthetic voice requires Windows; supply --audio on other systems")
    windows = Path(os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\\Windows")
    for path in (
        windows / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe",
        windows / "Sysnative" / "WindowsPowerShell" / "v1.0" / "powershell.exe",
    ):
        if path.is_file():
            return str(path)
    located = shutil.which("powershell.exe")
    if located:
        return located
    raise RuntimeError(
        "Windows PowerShell 5.1 executable not found. "
        "Supply a short WAV using --audio instead."
    )


def generate_windows_speech(wav_path: Path) -> None:
    """Use local Windows .NET speech synth. Never download speech audio."""
    executable = locate_windows_powershell()
    # Use an environment variable for the WAV destination: '-Command' command
    # text arguments are not reliably bound to param() across PowerShell hosts.
    code = (
        "Add-Type -AssemblyName System.Speech; "
        "$ErrorActionPreference = 'Stop'; "
        "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "try { $voice.SetOutputToWaveFile($env:TALENTX_SMOKE_WAV); "
        "$voice.Speak('Welcome to Talent X recruitment testing.') } "
        "finally { $voice.Dispose() }"
    )
    env = dict(os.environ)
    env["TALENTX_SMOKE_WAV"] = str(wav_path.resolve())
    process = subprocess.run(
        [executable, "-NoProfile", "-NonInteractive", "-Command", code],
        env=env, capture_output=True, text=True, timeout=45, check=False,
    )
    if process.returncode != 0 or not wav_path.is_file() or wav_path.stat().st_size < 1000:
        raise RuntimeError(
            "Windows speech synthesis failed. Pass --audio path_to_short_wav "
            "instead. " + process.stderr[-400:]
        )


def verify_whisper(audio: bytes, *, provider) -> dict:
    if not audio or len(audio) > 15 * 1024 * 1024:
        raise ValueError("Input WAV is empty or exceeds the 15 MB limit")
    started = perf_counter()
    result = provider.transcribe(audio, "sample.wav")
    clean = result.strip()
    if not clean:
        raise AssertionError("Whisper returned empty transcription")
    # Speech models vary in punctuation and brand spelling; only require
    # recognition of the clearly audible generic word.
    if "recruit" not in clean.lower():
        raise AssertionError(f"Expected recruitment vocabulary in transcription: {clean!r}")
    return {"model": "Whisper Base", "transcription": clean, "elapsed_seconds": round(perf_counter() - started, 3)}


def main() -> None:
    parser = argparse.ArgumentParser(description="CPU Whisper Base speech smoke test")
    parser.add_argument(
        "--audio", type=Path, default=None,
        help="Optional short WAV spoken in English containing 'recruitment'; "
             "without this, Windows generates a temporary synthetic voice",
    )
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        parser.error(
            "ffmpeg is not on PATH. Install ffmpeg for Windows, then reopen PowerShell "
            "and confirm: ffmpeg -version"
        )

    import psutil
    free = psutil.virtual_memory().available / (1024 ** 3)
    print(f"Available RAM: {free:.2f} GiB", flush=True)
    if free < 2.0:
        raise SystemExit("Whisper smoke test skipped: less than 2 GiB physical RAM free")

    from app.core.config import get_settings
    from app.inference.model_loader import ModelLoader
    from app.inference.providers.whisper_provider import WhisperProvider

    settings = get_settings()
    if settings.inference_device != "cpu":
        raise SystemExit("Use INFERENCE_DEVICE=cpu for this laptop smoke test")

    with TemporaryDirectory(prefix="talentx_whisper_") as directory:
        if args.audio is None:
            wav = Path(directory) / "synthetic.wav"
            print("Creating temporary synthetic WAV with Windows speech voice...", flush=True)
            generate_windows_speech(wav)
        else:
            wav = args.audio.resolve()
            if not wav.is_file() or wav.suffix.lower() != ".wav":
                parser.error("--audio must be an existing WAV file")
        audio = wav.read_bytes()
        if not audio.startswith(b"RIFF"):
            parser.error("Audio is not a valid RIFF WAV file")

        print("Transcribing locally with Whisper Base on CPU...", flush=True)
        provider = WhisperProvider(ModelLoader(settings))
        output = verify_whisper(audio, provider=provider)

    print("Whisper Base speech-to-text PASS", flush=True)
    for key, value in output.items():
        print(f"  {key}: {value}", flush=True)


if __name__ == "__main__":
    main()
