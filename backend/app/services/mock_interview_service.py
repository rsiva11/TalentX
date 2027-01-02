"""Candidate authentication, turn ownership and private voice mock sessions."""
from bson import ObjectId
from app.agents.interview_assistant.practice_feedback import practice_feedback
from app.agents.interview_assistant.schemas import MockInterviewSession, MockInterviewTurn
from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.repositories.job_repository import JobRepository
from app.repositories.mock_interview_repository import MockInterviewRepository
from app.services.resume_service import ResumeService
from app.orchestration.workflows.interview_graph import prepare_mock_interview
from app.speech.interview_session import synthesize_question, transcribe_turn

MAX_AUDIO_BYTES = 15 * 1024 * 1024

def session_view(doc: dict) -> MockInterviewSession:
    index = doc["current_index"]
    active = doc["status"] == "active"
    return MockInterviewSession(
        id=str(doc["_id"]), job_id=str(doc["job_id"]),
        job_title=doc["job_title"], status=doc["status"],
        current_question=index if active else None,
        question=doc["questions"][index] if active else None,
        question_count=len(doc["questions"]),
        turns=[MockInterviewTurn.model_validate(t) for t in doc.get("turns", [])],
    )

class MockInterviewService:
    def __init__(self, db):
        self.auth = ResumeService(db)
        self.jobs = JobRepository(db)
        self.sessions = MockInterviewRepository(db)

    async def start(self, token, body):
        candidate = await self.auth._candidate(token)
        job = await self.jobs.get_published(ObjectId(body.job_id))
        if job is None:
            raise NotFoundException("Published job not found")
        questions = await prepare_mock_interview(job, body.question_count)
        record = await self.sessions.create(candidate, job, questions.questions)
        return session_view(record)

    async def get(self, token, session_id):
        candidate = await self.auth._candidate(token)
        record = await self.sessions.get(candidate, session_id)
        if record is None:
            raise NotFoundException("Mock interview not found")
        return session_view(record)

    async def feedback(self, token, session_id):
        view = await self.get(token, session_id)
        if view.status != "completed":
            raise ConflictException("Complete the practice session before requesting feedback")
        return practice_feedback(view)

    async def speak(self, token, session_id):
        view = await self.get(token, session_id)
        if view.question is None:
            raise ConflictException("Interview already completed")
        return await synthesize_question(view.question)

    async def answer(self, token, session_id, answer: str):
        candidate = await self.auth._candidate(token)
        record = await self.sessions.get(candidate, session_id)
        if record is None:
            raise NotFoundException("Mock interview not found")
        if record["status"] != "active":
            raise ConflictException("Interview already completed")
        answer = answer.strip()
        if not answer or len(answer) > 4000:
            raise BadRequestException("Answer must contain 1-4000 characters")
        index = record["current_index"]
        changed = await self.sessions.advance(
            candidate, session_id, index, answer, record["questions"][index],
            len(record["questions"]),
        )
        if changed is None:
            raise ConflictException("Interview turn changed; reload before answering")
        return session_view(changed)

    async def audio_answer(self, token, session_id, audio: bytes, filename: str):
        # Authorization before expensive Whisper inference.
        await self.get(token, session_id)
        if not audio or len(audio) > MAX_AUDIO_BYTES:
            raise BadRequestException("Audio must not exceed 15 MB")
        # Provider validates the supported extension and removes its temp file.
        transcript = await transcribe_turn(audio, filename)
        return await self.answer(token, session_id, transcript)

    async def delete(self, token, session_id):
        candidate = await self.auth._candidate(token)
        if not await self.sessions.delete(candidate, session_id):
            raise NotFoundException("Mock interview not found")
