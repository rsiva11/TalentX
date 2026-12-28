"""Tenant-authorized LLM preview; never save or publish without explicit HR action."""
from app.core.exceptions import ServiceUnavailableException
from app.inference.contracts import InferenceUnavailable, InvalidModelOutput
from app.orchestration.workflows.job_description_graph import generate_job_description
from app.security.rbac import Permission
from app.security.tenant_context import resolve_tenant_context


class JobDescriptionService:
    def __init__(self, db):
        self.db = db

    async def generate(self, token, tenant_id, body):
        await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.JOBS_MANAGE,
        )
        try:
            return await generate_job_description(body)
        except (InferenceUnavailable, InvalidModelOutput, TimeoutError) as exc:
            raise ServiceUnavailableException(
                "Local job description generation unavailable; retry or write a draft manually"
            ) from exc
