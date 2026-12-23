"""Lazy local Hugging Face loader. No model download occurs on module import."""
import os
from pathlib import Path
from threading import RLock

from app.inference.contracts import InferenceUnavailable
from app.inference.model_registry import model_registry


def prepare_cache(settings) -> Path:
    cache = settings.model_cache_path.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(cache)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    if settings.hf_hub_offline or settings.transformers_offline:
        os.environ["HF_HUB_OFFLINE"] = "1"
    return cache


class ModelLoader:
    """Per-process cache; do not load both multi-GB language models by default."""

    def __init__(self, settings):
        self.settings = settings
        self._models = {}
        self._lock = RLock()

    @property
    def cached_keys(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._models)

    def load(self, key: str):
        registry = model_registry()
        if key not in registry:
            raise ValueError("Model key is not allowed")
        with self._lock:
            if key in self._models:
                return self._models[key]
            spec = registry[key]
            cache = prepare_cache(self.settings)
            try:
                if spec.kind == "causal_lm":
                    from transformers import AutoModelForCausalLM, AutoTokenizer
                    import torch
                    device = "cuda" if self.settings.inference_device == "cuda" or (
                        self.settings.inference_device == "auto" and torch.cuda.is_available()
                    ) else "cpu"
                    if device == "cuda" and not torch.cuda.is_available():
                        raise InferenceUnavailable("CUDA requested but unavailable")
                    options = dict(cache_dir=str(cache), local_files_only=self.settings.hf_hub_offline)
                    tokenizer = AutoTokenizer.from_pretrained(spec.model_id, **options)
                    model = AutoModelForCausalLM.from_pretrained(
                        spec.model_id, attn_implementation="eager",
                        dtype=torch.float16 if device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True,
                        **options,
                    ).to(device).eval()
                    loaded = (tokenizer, model, device)
                elif spec.kind == "embedding":
                    from sentence_transformers import SentenceTransformer
                    loaded = SentenceTransformer(
                        spec.model_id, cache_folder=str(cache),
                        device=self._device(),
                        local_files_only=self.settings.hf_hub_offline,
                    )
                elif spec.kind == "speech_to_text":
                    import whisper
                    loaded = whisper.load_model(
                        "base", device=self._device(), download_root=str(cache / "whisper"),
                        in_memory=False,
                    )
                elif spec.kind == "text_to_speech":
                    from piper_tts import PiperVoice
                    voice_path = Path(self.settings.piper_voice_path).expanduser().resolve()
                    if not voice_path.is_file() or not voice_path.with_suffix(".onnx.json").is_file():
                        raise InferenceUnavailable(
                            "Piper voice .onnx and matching .onnx.json must be installed locally"
                        )
                    loaded = PiperVoice.load(str(voice_path), use_cuda=self._device() == "cuda")
                else:
                    raise ValueError("Unsupported model kind")
            except (ImportError, ModuleNotFoundError) as exc:
                raise InferenceUnavailable(
                    f"Missing local inference dependency for {key}; install requirements-inference.txt"
                ) from exc
            self._models[key] = loaded
            return loaded

    def _device(self):
        if self.settings.inference_device == "auto":
            import torch
            return "cuda" if torch.cuda.is_available() else "cpu"
        return self.settings.inference_device
