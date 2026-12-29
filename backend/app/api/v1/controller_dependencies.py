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

from app.controllers.notification_controller import NotificationController
from app.services.notification_service import NotificationService

def provide_notification_get_controller(db: MongoDBDependency) -> NotificationController:
    return NotificationController(NotificationService(db))

from app.controllers.inference_controller import InferenceController
from app.services.inference_service import InferenceService

def provide_inference_admin_get_controller(db: MongoDBDependency) -> InferenceController:
    return InferenceController(InferenceService(db))

from app.controllers.predictive_success_controller import PredictiveSuccessController
from app.services.predictive_success_service import PredictiveSuccessService

def provide_predictive_success_controller(db: MongoDBDependency) -> PredictiveSuccessController:
    return PredictiveSuccessController(PredictiveSuccessService(db))

from app.controllers.career_coach_controller import CareerCoachController
from app.services.career_coach_service import CareerCoachService

def provide_career_coach_controller(db: MongoDBDependency) -> CareerCoachController:
    return CareerCoachController(CareerCoachService(db))

from app.controllers.mock_interview_controller import MockInterviewController
from app.services.mock_interview_service import MockInterviewService

def provide_mock_interview_controller(db: MongoDBDependency) -> MockInterviewController:
    return MockInterviewController(MockInterviewService(db))

from app.controllers.job_intelligence_controller import JobIntelligenceController
from app.services.job_intelligence_service import JobIntelligenceService

def provide_job_intelligence_controller(db: MongoDBDependency) -> JobIntelligenceController:
    return JobIntelligenceController(JobIntelligenceService(db))

from app.controllers.knowledge_controller import KnowledgeController
from app.services.knowledge_service import KnowledgeService

def provide_knowledge_controller(db: MongoDBDependency) -> KnowledgeController:
    return KnowledgeController(KnowledgeService(db))

from app.controllers.resume_intelligence_controller import ResumeIntelligenceController
from app.services.resume_intelligence_service import ResumeIntelligenceService

def provide_resume_intelligence_controller(db: MongoDBDependency) -> ResumeIntelligenceController:
    return ResumeIntelligenceController(ResumeIntelligenceService(db))

from app.controllers.job_description_controller import JobDescriptionController
from app.services.job_description_service import JobDescriptionService

def provide_job_description_controller(db: MongoDBDependency) -> JobDescriptionController:
    return JobDescriptionController(JobDescriptionService(db))
