from fastapi import APIRouter
from app.api.v1.routes.directory_routes import router as directory_router
from app.api.v1.routes.department_routes import router as department_router
from app.api.v1.routes.monitoring_routes import router as monitoring_router 

from app.api.v1.routes.workforce_routes import router as workforce_router
from app.api.v1.system import router as system_router
from app.api.v1.routes.auth_routes import router as auth_router
from app.api.v1.routes.candidate_routes import router as candidate_router
from app.api.v1.routes.hr_routes import router as hr_router

from app.api.v1.routes.organization_routes import router as organization_router
from app.api.v1.routes.platform_admin_routes import router as platform_admin_router

from app.api.v1.routes.support_routes import router as support_router

from app.api.v1.routes.audit_routes import router as audit_router
from app.api.v1.routes.company_routes import router as company_router
from app.api.v1.routes.job_routes import router as job_router
from app.api.v1.routes.job_search_routes import router as job_search_router
from app.api.v1.routes.application_routes import router as application_router
from app.api.v1.routes.resume_routes import router as resume_router
from app.api.v1.routes.candidate_selection_routes import router as candidate_selection_router
from app.api.v1.routes.bias_audit_routes import router as bias_audit_router
from app.api.v1.routes.ats_routes import router as ats_router
from app.api.v1.routes.resume_builder_routes import router as resume_builder_router
from app.api.v1.routes.assessment_routes import router as assessment_router
from app.api.v1.routes.interview_routes import router as interview_router
from app.api.v1.routes.evaluation_routes import router as evaluation_router
from app.api.v1.routes.hiring_routes import router as hiring_router
from app.api.v1.routes.notification_routes import router as notification_router
from app.api.v1.routes.inference_admin_routes import router as inference_admin_router
from app.api.v1.routes.predictive_success_routes import router as predictive_success_router
from app.api.v1.routes.career_coach_routes import router as career_coach_router
from app.api.v1.routes.mock_interview_routes import router as mock_interview_router
from app.api.v1.routes.job_intelligence_routes import router as job_intelligence_router
from app.api.v1.routes.knowledge_routes import router as knowledge_router
from app.api.v1.routes.resume_intelligence_routes import router as resume_intelligence_router
from app.api.v1.routes.job_description_routes import router as job_description_router

from app.api.v1.routes.workflow_routes import router as workflow_router

from app.api.v1.routes.recruitment_email_routes import router as recruitment_email_router

api_router = APIRouter()

api_router.include_router(system_router)
api_router.include_router(auth_router)
api_router.include_router(candidate_router)
api_router.include_router(hr_router)
api_router.include_router(organization_router)
api_router.include_router(platform_admin_router)
api_router.include_router(support_router)
api_router.include_router(audit_router)
api_router.include_router(company_router)
api_router.include_router(job_router)
api_router.include_router(job_search_router)
api_router.include_router(application_router)
api_router.include_router(resume_router)
api_router.include_router(candidate_selection_router)
api_router.include_router(bias_audit_router)
api_router.include_router(ats_router)
api_router.include_router(resume_builder_router)
api_router.include_router(assessment_router)
api_router.include_router(interview_router)
api_router.include_router(evaluation_router)
api_router.include_router(hiring_router)
api_router.include_router(notification_router)
api_router.include_router(inference_admin_router)
api_router.include_router(predictive_success_router)
api_router.include_router(career_coach_router)
api_router.include_router(mock_interview_router)
api_router.include_router(job_intelligence_router)
api_router.include_router(knowledge_router)
api_router.include_router(resume_intelligence_router)
api_router.include_router(job_description_router)

api_router.include_router(workflow_router)

api_router.include_router(recruitment_email_router)

api_router.include_router(workforce_router)

api_router.include_router(monitoring_router)

api_router.include_router(department_router)

api_router.include_router(directory_router)
