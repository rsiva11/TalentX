"""Generate a short private mock interview question set using local inference."""
from app.agents.interview_assistant.prompts import interview_prompt
from app.agents.interview_assistant.schemas import MockInterviewQuestions
from app.inference.contracts import InvalidModelOutput

from app.observability.agent_metrics import monitor_agent


class InterviewAssistantAgent:
    def __init__(self, gateway):
        self.gateway = gateway

    @monitor_agent("interview_assistant")
    async def prepare(self, job: dict, question_count: int) -> MockInterviewQuestions:
        questions, _ = await self.gateway.generate_json(
            interview_prompt(job, question_count), MockInterviewQuestions
        )
        if len(questions.questions) != question_count:
            raise InvalidModelOutput("Interview question count mismatch")
        return questions
