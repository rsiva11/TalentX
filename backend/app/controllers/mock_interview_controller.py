"""Candidate voice mock interview HTTP presentation boundary."""
from app.utils.responses import success_response

class MockInterviewController:
    def __init__(self, service):
        self.service = service

    async def start(self, token, body):
        return success_response(await self.service.start(token, body),
                                "Private mock interview started")

    async def get(self, token, session_id):
        return success_response(await self.service.get(token, session_id))

    async def answer(self, token, session_id, answer):
        return success_response(await self.service.answer(token, session_id, answer),
                                "Interview answer saved")

    async def audio_answer(self, token, session_id, audio, filename):
        return success_response(
            await self.service.audio_answer(token, session_id, audio, filename),
            "Spoken answer transcribed and saved",
        )

    async def feedback(self, token, session_id):
        return success_response(await self.service.feedback(token, session_id))

    async def speak(self, token, session_id):
        return await self.service.speak(token, session_id)

    async def delete(self, token, session_id):
        await self.service.delete(token, session_id)
