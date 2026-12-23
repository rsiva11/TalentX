"""Loopback-only Ollama CPU provider: no native llama-cpp-python wheels.

The provider is an inference integration, not an HTTP endpoint. Authorization
and recruitment safety checks remain in the calling domain service.
"""
import httpx

from app.inference.contracts import InferenceUnavailable

# Hard-coded local tags, created from the already-approved Q4_K_M GGUF files.
APPROVED_OLLAMA_TAGS = {
    "smollm": "talentx-smollm2-q4",
    "phi": "talentx-phi35-q4",
}
ALLOWED_OLLAMA_ENDPOINTS = {
    "http://127.0.0.1:11434",
    "http://localhost:11434",
}


class OllamaProvider:
    def __init__(self, settings):
        self.settings = settings
        self.url = settings.ollama_base_url.rstrip("/")
        if self.url not in ALLOWED_OLLAMA_ENDPOINTS:
            raise ValueError("Ollama must run on localhost:11434")

    def generate(self, key: str, prompt: str, max_new_tokens: int) -> dict:
        if key not in APPROVED_OLLAMA_TAGS:
            raise ValueError("Model not approved for local Ollama")
        if not 1 <= max_new_tokens <= 384:
            raise ValueError("Invalid generation limit")
        request = {
            "model": APPROVED_OLLAMA_TAGS[key],
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You help with recruitment tasks. Never decide whether to hire "
                        "or reject a candidate; recommendations require authorized human review."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "keep_alive": 0,
            "options": {
                "num_gpu": 0,
                "num_ctx": self.settings.inference_gguf_context_tokens,
                "num_thread": self.settings.inference_gguf_threads,
                "num_batch": self.settings.inference_gguf_batch_size,
                "num_predict": max_new_tokens,
                "temperature": 0,
            },
        }
        try:
            with httpx.Client(
                timeout=self.settings.inference_timeout_seconds,
                trust_env=False,
            ) as client:
                response = client.post(self.url + "/api/chat", json=request)
                response.raise_for_status()
                result = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise InferenceUnavailable(
                    f"Local Ollama model {APPROVED_OLLAMA_TAGS[key]} is missing. "
                    f"Run python scripts/setup_ollama_models.py --models {key}"
                ) from exc
            raise InferenceUnavailable(
                f"Local Ollama returned HTTP {exc.response.status_code}"
            ) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise InferenceUnavailable(
                "Ollama is unavailable on localhost:11434 or returned invalid JSON. "
                "Install and launch Ollama for Windows."
            ) from exc

        if not isinstance(result, dict):
            raise InferenceUnavailable("Ollama response must be a JSON object")
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise InferenceUnavailable("Ollama response did not contain valid text")
        return {
            "text": content.strip(),
            "prompt_tokens": int(result.get("prompt_eval_count") or 0),
            "completion_tokens": int(result.get("eval_count") or 0),
        }
