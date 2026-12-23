"""Download only the approved en_US-lessac-medium Piper voice and its config.

Voice files are external artifacts, intentionally excluded from Git.
Run: python scripts/download_piper_voice.py
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

VOICE_REPOSITORY = "rhasspy/piper-voices"
VOICE_SUBFOLDER = "en/en_US/lessac/medium"
VOICE_BASENAME = "en_US-lessac-medium.onnx"
VOICE_FILES = (VOICE_BASENAME, VOICE_BASENAME + ".json")


def download_voice(directory: Path) -> list[Path]:
    from huggingface_hub import hf_hub_download

    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    output = []
    for filename in VOICE_FILES:
        destination = directory / filename
        if destination.is_file() and destination.stat().st_size > 0:
            print(f"Already present: {destination}", flush=True)
            output.append(destination)
            continue
        print(f"Downloading approved Piper voice file: {filename}", flush=True)
        source = Path(hf_hub_download(
            repo_id=VOICE_REPOSITORY,
            filename=f"{VOICE_SUBFOLDER}/{filename}",
        ))
        if not source.is_file():
            raise RuntimeError(f"Voice file not found in approved repository: {filename}")
        shutil.copyfile(source, destination)
        output.append(destination)
        print(f"Saved: {destination}", flush=True)
    return output


def main() -> None:
    from app.core.config import get_settings
    settings = get_settings()
    destination = Path(settings.piper_voice_path).expanduser().resolve()
    if destination.name != VOICE_BASENAME:
        raise SystemExit(
            f"Configured Piper voice must be named {VOICE_BASENAME}; got {destination}"
        )
    files = download_voice(destination.parent)
    print("Piper voice files ready:", flush=True)
    for file in files:
        print(f"  {file} ({file.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
