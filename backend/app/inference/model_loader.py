"""Lazy, CPU-friendly text inference, plus independent embedding/speech loaders.

GGUF is the default. A shared RLock holds the selected text model through
generation, so another request cannot unload its weights mid-inference.
Only one causal model may remain resident in this Python process.
"""
import gc
import os
from contextlib import contextmanager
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
    """One resident language model; embeddings and speech use separate caches."""

    def __init__(self, settings):
        self.settings = settings
        self._models = {}
        self._lock = RLock()
        self._active_language_key = None

    @property
    def cached_keys(self) -> tuple[str, ...]:
        with self._lock:
            # Ollama releases weights after every request (keep_alive=0).
            # A cached handle is not evidence that a model is loaded.
            if getattr(self.settings, "inference_runtime", "") == "ollama":
                return ()
            return tuple(self._models)

    @contextmanager
    def use_language_model(self, key: str):
        """Keep the model lock until the generation call has fully completed."""
        if key not in ("smollm", "phi"):
            raise ValueError("Only configured language models can be leased")
        with self._lock:
            yield self._load_locked(key)

    def load(self, key: str):
        """Load on demand; use use_language_model() for text generation."""
        with self._lock:
            return self._load_locked(key)

    def _unload_language_models(self):
        for key in ("smollm", "phi"):
            old = self._models.pop(key, None)
            if old is not None:
                # llama-cpp-python holds native allocations outside Python GC.
                close = getattr(old, "close", None)
                if callable(close):
                    close()
                del old
        self._active_language_key = None
        gc.collect()

    def _load_gguf_model(self, key, spec):
        from benchmarks.resource_policy import InsufficientMemory, check_headroom

        if self.settings.inference_device != "cpu":
            raise InferenceUnavailable(
                "TalentX GGUF laptop profile is CPU-only; set INFERENCE_DEVICE=cpu"
            )
        try:
            check_headroom(key, "cpu", runtime="gguf")
        except InsufficientMemory as exc:
            raise InferenceUnavailable(str(exc)) from exc

        path = (self.settings.gguf_path / key / spec.gguf_filename).resolve()
        # Never select a filename supplied by an API request or a path traversal.
        expected_dir = (self.settings.gguf_path / key).resolve()
        if path.parent != expected_dir or not path.is_file():
            raise InferenceUnavailable(
                f"GGUF checkpoint missing for {key}. Run "
                f"'python scripts/download_models.py --models {key}'."
            )
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise InferenceUnavailable(
                "llama-cpp-python is not installed. See backend/docs/inference.md."
            ) from exc

        return Llama(
            model_path=str(path),
            n_ctx=self.settings.inference_gguf_context_tokens,
            n_threads=self.settings.inference_gguf_threads,
            n_batch=self.settings.inference_gguf_batch_size,
            n_gpu_layers=0,
            use_mmap=True,
            use_mlock=False,
            verbose=False,
        )

    def _load_transformers_model(self, spec, cache):
        from benchmarks.resource_policy import InsufficientMemory, check_headroom
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch

        device = "cuda" if self.settings.inference_device == "cuda" or (
            self.settings.inference_device == "auto" and torch.cuda.is_available()
        ) else "cpu"
        if device == "cuda" and not torch.cuda.is_available():
            raise InferenceUnavailable("CUDA requested but unavailable")
        try:
            check_headroom(spec.key, device, runtime="transformers")
        except InsufficientMemory as exc:
            raise InferenceUnavailable(str(exc)) from exc

        options = dict(cache_dir=str(cache), local_files_only=self.settings.hf_hub_offline)
        tokenizer = AutoTokenizer.from_pretrained(spec.model_id, **options)
        model = AutoModelForCausalLM.from_pretrained(
            spec.model_id, attn_implementation="eager",
            dtype=torch.float16 if device == "cuda" else torch.float32,
            low_cpu_mem_usage=True, **options,
        ).to(device).eval()
        return (tokenizer, model, device)

    def _load_locked(self, key: str):
        registry = model_registry()
        if key not in registry:
            raise ValueError("Model key is not allowed")
        spec = registry[key]
        if key in self._models:
            return self._models[key]
        if spec.kind == "causal_lm":
            # Switching models first releases the old model's memory.
            if self._active_language_key is not None:
                self._unload_language_models()
            runtime = getattr(self.settings, "inference_runtime", "transformers")
            if runtime == "ollama":
                # The Ollama server owns native CPU weights. Only this small
                # local model selector is cached in our Python process.
                loaded = {"model_key": key}
            elif runtime == "gguf":
                loaded = self._load_gguf_model(key, spec)
            elif runtime == "transformers":
                loaded = self._load_transformers_model(spec, prepare_cache(self.settings))
            else:
                raise ValueError("Unsupported inference runtime")
            self._active_language_key = key
        else:
            cache = prepare_cache(self.settings)
            try:
                if spec.kind == "embedding":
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
