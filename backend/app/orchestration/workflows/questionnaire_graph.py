"""Construct the questionnaire agent from the existing local inference gateway."""
from app.agents.questionnaire_preparation import QuestionnairePreparationAgent
from app.inference.client import local_inference

async def generate_questionnaire(job: dict, *, count: int, difficulty: str):
    agent = QuestionnairePreparationAgent(local_inference())
    return await agent.generate(job, count=count, difficulty=difficulty)
