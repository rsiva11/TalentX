"""Small public internal API for domain services to use inference."""
from app.inference.gateway import InferenceGateway
from app.inference.model_manager import get_model_manager


def local_inference() -> InferenceGateway:
    return InferenceGateway(get_model_manager())
