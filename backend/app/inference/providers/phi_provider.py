"""Shared causal language-provider contract for GGUF CPU and legacy Transformers."""
from time import perf_counter

from app.inference.contracts import GenerationResult
from app.inference.model_registry import model_registry

SYSTEM_PROMPT = (
    "You help with recruitment tasks. Never decide whether to hire or reject "
    "a candidate; recommendations require authorized human review."
)


class LocalCausalProvider:
    def __init__(self, loader, key: str):
        if key not in ("smollm", "phi"):
            raise ValueError("Only configured causal models are supported")
        self.loader = loader
        self.key = key

    def generate(self, prompt: str, *, max_new_tokens: int | None = None) -> GenerationResult:
        started = perf_counter()
        spec = model_registry()[self.key]
        token_limit = min(max_new_tokens or spec.max_new_tokens, spec.max_new_tokens)
        with self.loader.use_language_model(self.key) as loaded:
            runtime = getattr(self.loader.settings, "inference_runtime", "transformers")
            if runtime == "ollama":
                from app.inference.providers.ollama_provider import OllamaProvider
                result = OllamaProvider(self.loader.settings).generate(
                    self.key, prompt, token_limit,
                )
            elif runtime == "gguf":
                result = self._generate_gguf(
                    loaded, spec, prompt, token_limit,
                )
            else:
                result = self._generate_transformers(
                    loaded, spec, prompt, token_limit,
                )
        return GenerationResult(
            text=result["text"], model_key=self.key, model_id=spec.model_id,
            prompt_tokens=result["prompt_tokens"],
            completion_tokens=result["completion_tokens"],
            latency_seconds=perf_counter() - started, attempts=1,
        )

    def _generate_gguf(self, model, spec, prompt: str, token_limit: int) -> dict:
        # Reserve tokens for system message and chat formatting.
        context_size = self.loader.settings.inference_gguf_context_tokens
        input_limit = min(spec.max_input_tokens, context_size - token_limit - 128)
        if input_limit <= 0:
            raise ValueError("GGUF context too small for requested output")
        prompt_tokens = len(model.tokenize(prompt.encode("utf-8"), add_bos=False))
        if prompt_tokens > input_limit:
            raise ValueError("Prompt exceeds quantized model context budget")
        response = model.create_chat_completion(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            max_tokens=token_limit,
            temperature=0.0,
        )
        choices = response.get("choices") or []
        if not choices:
            raise RuntimeError("Local GGUF model returned no choices")
        value = choices[0].get("message", {}).get("content")
        if not isinstance(value, str):
            raise RuntimeError("Local GGUF model returned invalid text")
        usage = response.get("usage") or {}
        return {
            "text": value.strip(),
            "prompt_tokens": int(usage.get("prompt_tokens", prompt_tokens)),
            "completion_tokens": int(usage.get("completion_tokens", 0)),
        }

    @staticmethod
    def _generate_transformers(loaded, spec, prompt: str, token_limit: int) -> dict:
        import torch

        tokenizer, model, device = loaded
        encoded = tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            add_generation_prompt=True, tokenize=True,
            return_tensors="pt", return_dict=True,
        )
        input_ids = encoded["input_ids"]
        if input_ids.shape[-1] > spec.max_input_tokens:
            raise ValueError("Request exceeds configured model context budget")
        encoded = {k: v.to(device) for k, v in encoded.items()}
        with torch.inference_mode():
            outputs = model.generate(
                **encoded, max_new_tokens=token_limit,
                do_sample=False, pad_token_id=tokenizer.eos_token_id,
            )
        generated = outputs[0][input_ids.shape[-1]:]
        return {
            "text": tokenizer.decode(generated, skip_special_tokens=True).strip(),
            "prompt_tokens": int(input_ids.shape[-1]),
            "completion_tokens": int(generated.shape[-1]),
        }


class PhiProvider(LocalCausalProvider):
    def __init__(self, loader):
        super().__init__(loader, "phi")
