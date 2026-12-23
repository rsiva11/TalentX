"""Explicit model prefetch. Importing TalentX does NOT fetch weights."""
import argparse
import os
import sys
from pathlib import Path

from huggingface_hub.utils import EntryNotFoundError, RepositoryNotFoundError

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


def download_gguf_model(spec, destination: Path) -> Path:
    """Download exactly one pinned GGUF, avoiding Windows cache symlinks."""
    from huggingface_hub import hf_hub_download

    if not spec.gguf_repo or not spec.gguf_filename:
        raise ValueError("Only allowlisted language checkpoints may be downloaded")
    destination.mkdir(parents=True, exist_ok=True)
    try:
        saved = Path(hf_hub_download(
            repo_id=spec.gguf_repo,
            filename=spec.gguf_filename,
            local_dir=str(destination),
        ))
    except (EntryNotFoundError, RepositoryNotFoundError) as exc:
        raise RuntimeError(
            f"Approved GGUF checkpoint no longer available: "
            f"{spec.gguf_repo}/{spec.gguf_filename}. "
            "Do not download a different quantization without updating "
            "the verified allowlist."
        ) from exc
    if not saved.is_file() or saved.name != spec.gguf_filename:
        raise RuntimeError("Hugging Face returned an unexpected GGUF checkpoint")
    return saved


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", choices=list(model_registry()),
                        default=["smollm", "bge"])
    parser.add_argument(
        "--runtime", choices=["ollama", "gguf", "transformers"], default=None,
        help="Override the configured language-model runtime for downloading only",
    )
    args = parser.parse_args()
    settings = get_settings()
    if settings.hf_hub_offline:
        parser.error("Disable HF_HUB_OFFLINE to fetch missing weights")
    runtime = args.runtime or settings.inference_runtime
    # Both Ollama and the native GGUF runtime consume the *same* local
    # Q4_K_M checkpoint. Transformers needs separate safetensors weights.
    # Only BGE/Whisper or explicit Transformers mode need HF's old cache.
    cache = prepare_cache(settings)
    for key in args.models:
        spec = model_registry()[key]
        if key == "piper":
            parser.error("Piper voice must be installed via its upstream downloader; see docs/inference.md")
        if key == "whisper":
            import whisper
            print("Downloading Whisper base to", cache / "whisper")
            whisper.load_model("base", download_root=str(cache / "whisper"), device="cpu")
        elif spec.kind == "causal_lm" and runtime in ("ollama", "gguf"):
            destination = settings.gguf_path / key
            print("Downloading quantized Q4_K_M checkpoint", key, spec.gguf_repo, flush=True)
            saved = download_gguf_model(spec, destination)
            print("Saved at", saved, flush=True)
        else:
            print("Downloading required Hugging Face files for", key, spec.model_id, "into", cache)
            download_hf_snapshot(spec.model_id, cache)
        print("Cached", key)


if __name__ == "__main__":
    main()
