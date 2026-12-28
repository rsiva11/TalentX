"""Platform-admin-only synthetic training diagnostics."""
from app.orchestration.workflows.predictive_success_graph import run_experimental_analysis
from app.security.authorization import require_platform_admin

class PredictiveSuccessService:
    def __init__(self, db):
        self.db = db

    async def experiment(self, token, body):
        await require_platform_admin(self.db, token)
        return await run_experimental_analysis(body.samples, body.seed)
