"""Register pre-downloaded allowlisted Q4_K_M files in local Ollama.

This script does not download model weights or contact Ollama cloud services.
Requires the official Windows Ollama application running on localhost.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.inference.model_registry import model_registry
from app.inference.providers.ollama_provider import APPROVED_OLLAMA_TAGS


def make_modelfile(checkpoint: Path, *, context_tokens: int) -> str:
    """Ollama Modelfile FROM may point to an absolute local GGUF."""
    path = checkpoint.resolve()
    if not path.is_file() or path.suffix.lower() != ".gguf":
        raise FileNotFoundError(f"GGUF checkpoint missing: {path}")
    # Use POSIX-style separators and quotes for Windows paths with spaces.
    if '"' in str(path) or "\n" in str(path):
        raise ValueError("Checkpoint path contains invalid characters")
    return f'FROM "{path.as_posix()}"\nPARAMETER num_ctx {context_tokens}\n'


def register(key: str, settings) -> None:
    spec = model_registry()[key]
    checkpoint = settings.gguf_path / key / spec.gguf_filename
    modelfile = make_modelfile(
        checkpoint, context_tokens=settings.inference_gguf_context_tokens,
    )
    with tempfile.TemporaryDirectory(prefix="talentx_ollama_") as folder:
        filepath = Path(folder) / "Modelfile"
        filepath.write_text(modelfile, encoding="utf-8")
        tag = APPROVED_OLLAMA_TAGS[key]
        print(f"Registering {tag} from {checkpoint}", flush=True)
        try:
            subprocess.run(
                ["ollama", "create", tag, "-f", str(filepath)],
                check=True, timeout=300,
            )
        except FileNotFoundError as exc:
            raise SystemExit(
                "Ollama not installed. Install from https://ollama.com/download/windows"
            ) from exc
        except subprocess.CalledProcessError as exc:
            raise SystemExit(
                "Could not create local Ollama model. Launch Ollama and check its logs."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise SystemExit(
                "Ollama model registration timed out. Check Ollama server status."
            ) from exc
        print(f"Registered local Ollama model: {tag}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Register already-downloaded Q4_K_M GGUF files in local Ollama"
    )
    parser.add_argument("--models", nargs="+", choices=list(APPROVED_OLLAMA_TAGS),
                        default=["smollm"])
    args = parser.parse_args()
    from app.core.config import get_settings
    settings = get_settings()
    if settings.inference_runtime != "ollama":
        parser.error("Set INFERENCE_RUNTIME=ollama in backend/.env first")
    for key in dict.fromkeys(args.models):
        try:
            register(key, settings)
        except FileNotFoundError as exc:
            parser.error(str(exc) + "; first run scripts/download_models.py")


if __name__ == "__main__":
    main()
