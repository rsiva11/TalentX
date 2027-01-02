"""AI proposes MCQ drafts; publication requires human review."""
from app.agents.questionnaire_preparation.prompts import question_prompt
from app.agents.questionnaire_preparation.schemas import GeneratedQuestionSet
from app.inference.contracts import InvalidModelOutput

from app.observability.agent_metrics import monitor_agent


class QuestionnairePreparationAgent:
    def __init__(self, gateway):
        self.gateway = gateway

    @monitor_agent("questionnaire_preparation")
    async def generate(self, job: dict, *, count: int, difficulty: str) -> GeneratedQuestionSet:
        result, _ = await self.gateway.generate_json(
            question_prompt(job, count, difficulty), GeneratedQuestionSet,
        )
        if len(result.questions) != count:
            raise InvalidModelOutput("Model returned incorrect question count")
        return result
