"""FastAPI controller composition: routes do not construct services.

This module is the dependency-injection boundary between transport and domain.
"""
from app.dependencies import MongoDBDependency, RedisDependency

from app.controllers.auth_controller import AuthController
from app.services.auth_service import AuthService

def provide_auth_get_auth_controller(db: MongoDBDependency, redis: RedisDependency) -> AuthController:
    return AuthController(AuthService(db, redis))

from app.controllers.candidate_controller import CandidateProfileController
from app.services.candidate_profile_service import CandidateProfileService

def provide_candidate_get_profile_controller(db: MongoDBDependency) -> CandidateProfileController:
    return CandidateProfileController(CandidateProfileService(db))

from app.controllers.candidate_controller import CandidateController
from app.services.candidate_service import CandidateService

def provide_candidate_get_candidate_controller(db: MongoDBDependency, redis: RedisDependency) -> CandidateController:
    return CandidateController(CandidateService(db, redis))

from app.controllers.hr_controller import HRController
from app.services.hr_service import HRService

def provide_hr_get_controller(db: MongoDBDependency) -> HRController:
    return HRController(HRService(db))

from app.controllers.organization_controller import OrganizationController
from app.services.organization_service import OrganizationService

def provide_organization_get_controller(db: MongoDBDependency) -> OrganizationController:
    return OrganizationController(OrganizationService(db))

from app.controllers.platform_admin_controller import PlatformAdminController
from app.services.organization_service import OrganizationService

def provide_platform_admin_get_controller(db: MongoDBDependency) -> PlatformAdminController:
    return PlatformAdminController(OrganizationService(db))

from app.controllers.support_controller import SupportController
from app.services.support_service import SupportService

def provide_support_get_controller(db: MongoDBDependency) -> SupportController:
    return SupportController(SupportService(db))

from app.controllers.audit_controller import AuditController
from app.services.audit_service import AuditService

def provide_audit_get_controller(db: MongoDBDependency) -> AuditController:
    return AuditController(AuditService(db))

from app.controllers.company_controller import CompanyController
from app.services.company_service import CompanyService

def provide_company_get_controller(db: MongoDBDependency) -> CompanyController:
    return CompanyController(CompanyService(db))

from app.controllers.job_controller import JobController
from app.services.job_service import JobService

def provide_job_controller(db: MongoDBDependency) -> JobController:
    return JobController(JobService(db))

from app.controllers.job_search_controller import JobSearchController
from app.services.job_search_service import JobSearchService

def provide_job_search_get_controller(db: MongoDBDependency) -> JobSearchController:
    return JobSearchController(JobSearchService(db))

from app.controllers.application_controller import ApplicationController
from app.services.application_service import ApplicationService

def provide_application_controller(db: MongoDBDependency) -> ApplicationController:
    return ApplicationController(ApplicationService(db))

from app.controllers.resume_controller import ResumeController
from app.services.resume_service import ResumeService

def provide_resume_controller(db: MongoDBDependency) -> ResumeController:
    return ResumeController(ResumeService(db))

from app.controllers.candidate_selection_controller import CandidateSelectionController
from app.services.candidate_selection_service import CandidateSelectionService

def provide_candidate_selection_controller(db: MongoDBDependency) -> CandidateSelectionController:
    return CandidateSelectionController(CandidateSelectionService(db))

from app.controllers.bias_audit_controller import BiasAuditController
from app.services.bias_audit_service import BiasAuditService

def provide_bias_audit_controller(db: MongoDBDependency) -> BiasAuditController:
    return BiasAuditController(BiasAuditService(db))

from app.controllers.ats_controller import ATSController
from app.services.ats_service import ATSService

def provide_ats_get_controller(db: MongoDBDependency) -> ATSController:
    return ATSController(ATSService(db))

from app.controllers.resume_builder_controller import ResumeBuilderController
from app.services.resume_builder_service import ResumeBuilderService

def provide_resume_builder_get_controller(db: MongoDBDependency) -> ResumeBuilderController:
    return ResumeBuilderController(ResumeBuilderService(db))

from app.controllers.assessment_controller import AssessmentController
from app.services.assessment_service import AssessmentService

def provide_assessment_controller(db: MongoDBDependency) -> AssessmentController:
    return AssessmentController(AssessmentService(db))

from app.controllers.interview_controller import InterviewController
from app.services.interview_service import InterviewService

def provide_interview_controller(db: MongoDBDependency) -> InterviewController:
    return InterviewController(InterviewService(db))

from app.controllers.evaluation_controller import EvaluationController
from app.services.evaluation_service import EvaluationService

def provide_evaluation_controller(db: MongoDBDependency) -> EvaluationController:
    return EvaluationController(EvaluationService(db))

from app.controllers.hiring_controller import HiringController
from app.services.hiring_service import HiringService

def provide_hiring_controller(db: MongoDBDependency) -> HiringController:
    return HiringController(HiringService(db))
