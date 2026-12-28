"""HR authorization and tenant isolation for non-decisional debate reports."""
from app.agents.debate_panel.schemas import PanelEvidence
from app.core.exceptions import NotFoundException, ForbiddenException
from app.orchestration.workflows.debate_graph import run_debate
from app.repositories.evaluation_repository import EvaluationEvidenceRepository
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context


class EvaluationService:
    def __init__(self, db):
        self.db = db
        self.repo = EvaluationEvidenceRepository(db)

    async def panel(self, token, tenant_id, application_id):
        actor = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.APPLICATIONS_REVIEW,
        )
        if actor.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("Recruiter role required for evaluation")
        data = await self.repo.collect(tenant_id, application_id)
        if data is None:
            raise NotFoundException("Application evidence not found")
        return await run_debate(PanelEvidence.model_validate(data))
