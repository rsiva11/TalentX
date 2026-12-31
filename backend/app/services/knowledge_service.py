"""Platform admin authentication precedes all private knowledge operations."""
from bson import ObjectId
from app.core.exceptions import BadRequestException, NotFoundException, ServiceUnavailableException
from app.guardrails.exceptions import InputGuardrailViolation
from app.database.chromadb import get_vector_store
from app.inference.contracts import InferenceUnavailable, InvalidModelOutput
from app.repositories.knowledge_repository import KnowledgeRepository
from app.rag.ingestion import PLATFORM_KB_SCOPE, ingest_knowledge
from app.rag.pipeline import answer_knowledge
from app.security.authorization import require_platform_admin
from app.agents.knowledge_assistant.schemas import KnowledgeDocument

class KnowledgeService:
    def __init__(self, db):
        self.db = db
        self.repo = KnowledgeRepository(db)

    async def create(self, token, body):
        actor = await require_platform_admin(self.db, token)
        doc = await ingest_knowledge(
            self.repo, get_vector_store(), actor, body.title, body.content,
        )
        return KnowledgeDocument(id=str(doc["_id"]), title=doc["title"], status="ready")

    async def ask(self, token, body):
        await require_platform_admin(self.db, token)
        try:
            return await answer_knowledge(self.repo, get_vector_store(), body.question)
        except InputGuardrailViolation as exc:
            raise BadRequestException(str(exc)) from exc
        except (InferenceUnavailable, InvalidModelOutput, TimeoutError) as exc:
            raise ServiceUnavailableException("Knowledge inference unavailable") from exc

    async def delete(self, token, doc_id: ObjectId):
        await require_platform_admin(self.db, token)
        doc = await self.repo.deactivate(doc_id)
        if doc is None:
            raise NotFoundException("Knowledge document not found")
        # Deactivation occurs first: any leftover vector is rejected by Mongo verification.
        await get_vector_store().delete_source(PLATFORM_KB_SCOPE, str(doc_id))
