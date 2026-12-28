"""Knowledge-specific RAG pipeline; agent sees only verified Mongo passages."""
from app.agents.knowledge_assistant.agent import KnowledgeAssistantAgent
from app.agents.knowledge_assistant.schemas import KnowledgeAnswer, KnowledgeCitation
from app.inference.client import local_inference
from app.rag.retriever import retrieve_knowledge

async def answer_knowledge(repo, vectors, question: str) -> KnowledgeAnswer:
    evidence = await retrieve_knowledge(repo, vectors, question)
    draft = await KnowledgeAssistantAgent(local_inference()).answer(question, evidence)
    citations = [
        KnowledgeCitation(document_id=item["document_id"], title=item["title"],
                          excerpt=item["text"][:1200])
        for item in evidence
    ] if draft.supported else []
    return KnowledgeAnswer(
        answer=draft.answer, grounded=draft.supported, citations=citations,
    )
