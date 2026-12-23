"""CPU Piper smoke test that generates a temporary valid WAV file.

This uses TalentX's existing PiperProvider and an explicitly downloaded ONNX
voice. WAV is kept as synthetic test output, with no user input involved.
"""
import argparse
import io
import sys
import wave
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEST_TEXT = "Welcome to Talent X recruitment testing."


def verify_piper(provider, text: str) -> tuple[bytes, dict]:
    start = perf_counter()
    payload = provider.synthesize(text)
    with wave.open(io.BytesIO(payload), "rb") as wav:
        channels = wav.getnchannels()
        sample_rate = wav.getframerate()
        frame_count = wav.getnframes()
        duration = frame_count / sample_rate if sample_rate > 0 else 0
    if channels != 1 or sample_rate < 8000 or frame_count <= 0 or duration < 0.1:
        raise AssertionError(
            f"Unexpected Piper WAV: channels={channels}, rate={sample_rate}, "
            f"frames={frame_count}, seconds={duration:.2f}"
        )
    return payload, {
        "sample_rate_hz": sample_rate,
        "channels": channels,
        "duration_seconds": round(duration, 2),
        "wav_bytes": len(payload),
        "elapsed_seconds": round(perf_counter() - start, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="TalentX Piper local CPU audio smoke test")
    parser.add_argument(
        "--output", type=Path, default=Path("storage/tests/piper_smoke.wav"),
        help="Where to save the generated synthetic WAV for listening",
    )
    args = parser.parse_args()

    import psutil
    free = psutil.virtual_memory().available / (1024 ** 3)
    print(f"Available RAM: {free:.2f} GiB", flush=True)
    if free < 2.0:
        raise SystemExit("Piper test skipped: less than 2 GiB physical RAM available")

    from app.core.config import get_settings
    from app.inference.model_loader import ModelLoader
    from app.inference.providers.piper_provider import PiperProvider

    settings = get_settings()
    if settings.inference_device != "cpu":
        raise SystemExit("Use INFERENCE_DEVICE=cpu for the laptop Piper smoke test")
    voice = Path(settings.piper_voice_path).expanduser().resolve()
    config = voice.with_suffix(".onnx.json")
    if not voice.is_file() or not config.is_file():
        parser.error(
            f"Missing Piper voice/config: {voice} / {config}. "
            "Run python scripts/download_piper_voice.py"
        )
    print("Synthesizing recruitment test sentence with Piper on CPU...", flush=True)
    payload, metrics = verify_piper(PiperProvider(ModelLoader(settings)), TEST_TEXT)
    target = args.output.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    print("Piper TTS PASS", flush=True)
    print(f"  output: {target}", flush=True)
    for key, value in metrics.items():
        print(f"  {key}: {value}", flush=True)


if __name__ == "__main__":
    main()
