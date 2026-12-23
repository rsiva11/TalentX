"""Shared local causal-LM inference and Phi-3.5 provider."""
from time import perf_counter

from app.inference.contracts import GenerationResult
from app.inference.model_registry import model_registry


class LocalCausalProvider:
    def __init__(self, loader, key: str):
        if key not in ("smollm", "phi"):
            raise ValueError("Only configured causal models are supported")
        self.loader = loader
        self.key = key

    def generate(self, prompt: str, *, max_new_tokens: int | None = None) -> GenerationResult:
        import torch
        started = perf_counter()
        spec = model_registry()[self.key]
        tokenizer, model, device = self.loader.load(self.key)
        token_limit = min(max_new_tokens or spec.max_new_tokens, spec.max_new_tokens)
        encoded = tokenizer.apply_chat_template(
            [{"role": "system", "content": (
                "You help with recruitment tasks. Never decide whether to hire or reject "
                "a candidate; recommendations require authorized human review."
            )}, {"role": "user", "content": prompt}],
            add_generation_prompt=True, tokenize=True,
            return_tensors="pt", return_dict=True,
        )
        input_ids = encoded["input_ids"]
        if input_ids.shape[-1] > spec.max_input_tokens:
            raise ValueError("Request exceeds configured model context budget")
        encoded = {k: v.to(device) for k, v in encoded.items()}
        with torch.inference_mode():
            outputs = model.generate(
                **encoded,
                max_new_tokens=token_limit,
                do_sample=False, pad_token_id=tokenizer.eos_token_id,
            )
        generated = outputs[0][input_ids.shape[-1]:]
        return GenerationResult(
            text=tokenizer.decode(generated, skip_special_tokens=True).strip(),
            model_key=self.key, model_id=spec.model_id,
            prompt_tokens=int(input_ids.shape[-1]),
            completion_tokens=int(generated.shape[-1]),
            latency_seconds=perf_counter() - started, attempts=1,
        )


class PhiProvider(LocalCausalProvider):
    def __init__(self, loader):
        super().__init__(loader, "phi")
