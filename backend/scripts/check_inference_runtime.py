"""Validate local Ollama setup without loading any language-model weights."""
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.inference.providers.ollama_provider import APPROVED_OLLAMA_TAGS


def main() -> None:
    settings = get_settings()
    print("Configured inference runtime:", settings.inference_runtime)
    if settings.inference_runtime == "gguf":
        raise SystemExit(
            "This runtime uses the Windows llama-cpp-python native wheel. "
            "After Windows 0xC000001D, set INFERENCE_RUNTIME=ollama in backend/.env."
        )
    if settings.inference_runtime != "ollama":
        raise SystemExit("This check is only for Ollama inference")
    url = settings.ollama_base_url.rstrip("/") + "/api/tags"
    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=5) as response:
            catalog = json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise SystemExit(
            "Local Ollama server not available at http://127.0.0.1:11434. "
            "Install and launch Ollama for Windows first."
        ) from exc
    names = {entry.get("name", "") for entry in catalog.get("models", [])}
    for key, tag in APPROVED_OLLAMA_TAGS.items():
        present = any(name == tag or name.startswith(tag + ":") for name in names)
        print(f"{key} ({tag}):", "registered" if present else "not registered")
    if not any(name == APPROVED_OLLAMA_TAGS["smollm"] or name.startswith(
        APPROVED_OLLAMA_TAGS["smollm"] + ":"
    ) for name in names):
        raise SystemExit(
            "SmolLM2 is not registered. Run: "
            "python scripts/setup_ollama_models.py --models smollm"
        )
    print("Local Ollama API and SmolLM2 registration verified. "
          "You may run the SmolLM2 benchmark.")


if __name__ == "__main__":
    main()
