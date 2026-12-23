"""Explicit model prefetch. Importing TalentX does NOT fetch weights."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.inference.model_loader import prepare_cache
from app.inference.model_registry import model_registry

# Only artifacts consumed by Transformers and SentenceTransformers.
# Without this filter SmolLM2 downloads a separate ~6.85 GB ONNX export.
# fnmatch-style globs also include nested SentenceTransformers config files.
MODEL_ALLOW_PATTERNS = (
    "*.json",         # model/tokenizer configs and sharded safetensors indexes
    "*.safetensors",  # PyTorch inference weights
    "*.model",        # SentencePiece tokenizers
    "*.txt",          # BPE merges and vocabulary
)


def download_hf_snapshot(repo_id: str, cache: Path):
    """Reuse the existing Hub cache and avoid the Windows symlink-probe race."""
    from huggingface_hub import snapshot_download

    # Some Windows huggingface_hub versions race while checking whether
    # symlinks are available across concurrent workers (WinError 1314).
    # A single worker lets the Hub fall back to regular files safely,
    # without requiring administrator rights or re-downloading cached blobs.
    return snapshot_download(
        repo_id=repo_id,
        cache_dir=str(cache),
        allow_patterns=MODEL_ALLOW_PATTERNS,
        max_workers=1 if os.name == "nt" else 4,
    )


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
            print("Downloading required Transformers files for", key, spec.model_id, "into", cache)
            download_hf_snapshot(spec.model_id, cache)
        print("Cached", key)


if __name__ == "__main__":
    main()
