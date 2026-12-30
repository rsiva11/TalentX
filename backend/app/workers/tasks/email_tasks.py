"""Celery tasks carry identifiers only; MongoDB claims prevent duplicate submission."""
import asyncio
import logging

from bson import ObjectId
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.orchestration.workflows.recruitment_email_graph import build_delivery_graph
from app.repositories.recruitment_email_repository import RecruitmentEmailRepository
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)
DELIVER_TASK = "app.workers.tasks.email_tasks.deliver"


async def deliver_one(tenant_id, email_id):
    settings = get_settings()
    if not settings.recruitment_email_enabled:
        return
    if not ObjectId.is_valid(tenant_id) or not ObjectId.is_valid(email_id):
        return
    async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                                serverSelectionTimeoutMS=settings.mongodb_timeout_ms) as client:
        repo = RecruitmentEmailRepository(client[settings.mongodb_database])
        doc = await repo.claim(ObjectId(tenant_id), ObjectId(email_id))
        if not doc:
            return
        try:
            async with asyncio.timeout(100):
                result = await build_delivery_graph(tenant_id, email_id, doc["lease"], kind=doc["kind"]).ainvoke(
                    {}, {"recursion_limit": 4})
                outcome = result.get("outcome", "unknown")
        except Exception:
            # Do not log provider text, recipients, lease or message body.
            outcome = "unknown"
        await repo.finish(doc, outcome)
        logger.info("Recruitment email submission outcome: %s id=%s", outcome, email_id)


@celery_app.task(name=DELIVER_TASK, ignore_result=True, soft_time_limit=110, time_limit=120)
def deliver(tenant_id: str, email_id: str):
    asyncio.run(deliver_one(tenant_id, email_id))


async def due():
    settings = get_settings()
    if not settings.recruitment_email_enabled:
        return []
    async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                                serverSelectionTimeoutMS=settings.mongodb_timeout_ms) as client:
        repo = RecruitmentEmailRepository(client[settings.mongodb_database])
        return await repo.recover_and_due()


@celery_app.task(name="app.workers.tasks.email_tasks.sweep", ignore_result=True)
def sweep():
    for doc in asyncio.run(due()):
        celery_app.send_task(DELIVER_TASK, args=[str(doc["tenant_id"]), str(doc["_id"])],
                             expires=60)
