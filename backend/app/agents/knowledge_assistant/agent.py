"""Grounded answer generation with explicit insufficiency handling."""
from app.agents.knowledge_assistant.prompts import answer_prompt
from app.agents.knowledge_assistant.schemas import GroundedDraft

INSUFFICIENT = "Insufficient verified knowledge to answer this question."

class KnowledgeAssistantAgent:
    def __init__(self, gateway):
        self.gateway = gateway

    async def answer(self, question: str, evidence: list[dict]) -> GroundedDraft:
        if not evidence:
            return GroundedDraft(answer=INSUFFICIENT, supported=False)
        draft, _ = await self.gateway.generate_json(
            answer_prompt(question, evidence), GroundedDraft,
        )
        if not draft.supported:
            return GroundedDraft(answer=INSUFFICIENT, supported=False)
        return draft
