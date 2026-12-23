"""Explicit model prefetch. Importing TalentX does NOT fetch weights."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.inference.model_loader import prepare_cache
from app.inference.model_registry import model_registry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", choices=list(model_registry()),
                        default=["smollm", "bge"])
    args = parser.parse_args()
    settings = get_settings()
    if settings.hf_hub_offline:
        parser.error("Disable HF_HUB_OFFLINE to fetch missing weights")
    cache = prepare_cache(settings)
    for key in args.models:
        spec = model_registry()[key]
        if key == "piper":
            parser.error("Piper voice must be installed via its upstream downloader; see docs/inference.md")
        if key == "whisper":
            import whisper
            print("Downloading Whisper base to", cache / "whisper")
            whisper.load_model("base", download_root=str(cache / "whisper"), device="cpu")
        else:
            from huggingface_hub import snapshot_download
            print("Downloading", key, spec.model_id, "into", cache)
            snapshot_download(repo_id=spec.model_id, cache_dir=str(cache))
        print("Cached", key)


if __name__ == "__main__":
    main()
