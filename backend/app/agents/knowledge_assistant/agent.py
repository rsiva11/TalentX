"""Grounded answer generation with explicit insufficiency handling."""
from app.guardrails.input.prompt_injection_guard import inspect_untrusted_text
from app.security.pii_protection import contains_pii
from app.guardrails.retrieval.document_injection_guard import safe_evidence
from app.agents.knowledge_assistant.prompts import answer_prompt
from app.agents.knowledge_assistant.schemas import GroundedDraft

INSUFFICIENT = "Insufficient verified knowledge to answer this question."

from app.observability.agent_metrics import monitor_agent


class KnowledgeAssistantAgent:
    def __init__(self, gateway):
        self.gateway = gateway

    @monitor_agent("knowledge_assistant")
    async def answer(self, question: str, evidence: list[dict]) -> GroundedDraft:
        inspect_untrusted_text(question)
        evidence = [item for item in evidence if safe_evidence(item)
                    and not contains_pii(item["title"]) and not contains_pii(item["text"])]
        if not evidence:
            return GroundedDraft(answer=INSUFFICIENT, supported=False)
        draft, _ = await self.gateway.generate_json(
            answer_prompt(question, evidence), GroundedDraft,
        )
        if not draft.supported:
            return GroundedDraft(answer=INSUFFICIENT, supported=False)
        return draft
