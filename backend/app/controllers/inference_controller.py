"""HTTP-facing controller; authorization and execution stay in InferenceService."""
from app.services.inference_service import InferenceService


class InferenceController:
    def __init__(self, service: InferenceService):
        self.service = service

    async def models(self, token):
        return await self.service.catalog(token)

    async def generate(self, token, body):
        return await self.service.generate(token, body)

    async def structured(self, token, body):
        return await self.service.generate_json(token, body)

    async def transcribe(self, token, audio, filename):
        return await self.service.transcribe(token, audio, filename)

    async def synthesize(self, token, text):
        return await self.service.synthesize(token, text)
