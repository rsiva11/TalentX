"""SmolLM2 local text generation via Transformer chat templates."""
from app.inference.providers.phi_provider import LocalCausalProvider


class SmolLMProvider(LocalCausalProvider):
    def __init__(self, loader):
        super().__init__(loader, "smollm")
