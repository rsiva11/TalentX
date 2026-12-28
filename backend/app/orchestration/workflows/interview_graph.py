"""Inject local inference and job repository; state persistence stays in service."""
from app.agents.interview_assistant import InterviewAssistantAgent
from app.inference.client import local_inference

async def prepare_mock_interview(job: dict, question_count: int):
    agent = InterviewAssistantAgent(local_inference())
    return await agent.prepare(job, question_count)
