"""FastAPI controller composition root; feature routes never construct domain services."""

from app.controllers.directory_controller import DirectoryController
from app.services.directory_service import DirectoryService
from app.controllers.monitoring_controller import MonitoringController
from app.services.monitoring_service import MonitoringService
from app.controllers.department_controller import DepartmentController
from app.services.department_service import DepartmentService
from app.controllers.workforce_controller import WorkforceController
from app.services.workforce_service import WorkforceService
from app.controllers.recruitment_email_controller import RecruitmentEmailController
from app.services.recruitment_email_service import RecruitmentEmailService
from app.controllers.application_controller import ApplicationController
from app.controllers.assessment_controller import AssessmentController
from app.controllers.ats_controller import ATSController
from app.controllers.audit_controller import AuditController
from app.controllers.auth_controller import AuthController
from app.controllers.bias_audit_controller import BiasAuditController
from app.controllers.candidate_controller import CandidateController
from app.controllers.candidate_controller import CandidateProfileController
from app.controllers.candidate_selection_controller import CandidateSelectionController
from app.controllers.career_coach_controller import CareerCoachController
from app.controllers.company_controller import CompanyController
from app.controllers.evaluation_controller import EvaluationController
from app.controllers.workflow_controller import WorkflowController
from app.controllers.hiring_controller import HiringController
from app.controllers.hr_controller import HRController
from app.controllers.inference_controller import InferenceController
from app.controllers.interview_controller import InterviewController
from app.controllers.job_controller import JobController
from app.controllers.job_description_controller import JobDescriptionController
from app.controllers.job_intelligence_controller import JobIntelligenceController
from app.controllers.job_search_controller import JobSearchController
from app.controllers.knowledge_controller import KnowledgeController
from app.controllers.mock_interview_controller import MockInterviewController
from app.controllers.notification_controller import NotificationController
from app.controllers.organization_controller import OrganizationController
from app.controllers.platform_admin_controller import PlatformAdminController
from app.controllers.predictive_success_controller import PredictiveSuccessController
from app.controllers.resume_builder_controller import ResumeBuilderController
from app.controllers.resume_controller import ResumeController
from app.controllers.resume_intelligence_controller import ResumeIntelligenceController
from app.controllers.support_controller import SupportController
from app.dependencies import MongoDBDependency, RedisDependency
from app.services.application_service import ApplicationService
from app.services.assessment_service import AssessmentService
from app.services.ats_service import ATSService
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.bias_audit_service import BiasAuditService
from app.services.candidate_profile_service import CandidateProfileService
from app.services.candidate_selection_service import CandidateSelectionService
from app.services.candidate_service import CandidateService
from app.services.career_coach_service import CareerCoachService
from app.services.company_service import CompanyService
from app.services.evaluation_service import EvaluationService
from app.services.workflow_service import WorkflowService
from app.services.hiring_service import HiringService
from app.services.hr_service import HRService
from app.services.inference_service import InferenceService
from app.services.interview_service import InterviewService
from app.services.job_description_service import JobDescriptionService
from app.services.job_intelligence_service import JobIntelligenceService
from app.services.job_search_service import JobSearchService
from app.services.job_service import JobService
from app.services.knowledge_service import KnowledgeService
from app.services.mock_interview_service import MockInterviewService
from app.services.notification_service import NotificationService
from app.services.organization_service import OrganizationService
from app.services.predictive_success_service import PredictiveSuccessService
from app.services.resume_builder_service import ResumeBuilderService
from app.services.resume_intelligence_service import ResumeIntelligenceService
from app.services.resume_service import ResumeService
from app.services.support_service import SupportService


def provide_auth_get_auth_controller(db: MongoDBDependency, redis: RedisDependency) -> AuthController:
    return AuthController(AuthService(db, redis))


def provide_candidate_get_profile_controller(db: MongoDBDependency) -> CandidateProfileController:
    return CandidateProfileController(CandidateProfileService(db))


def provide_candidate_get_candidate_controller(db: MongoDBDependency, redis: RedisDependency) -> CandidateController:
    return CandidateController(CandidateService(db, redis))


def provide_hr_get_controller(db: MongoDBDependency) -> HRController:
    return HRController(HRService(db))


def provide_organization_get_controller(db: MongoDBDependency) -> OrganizationController:
    return OrganizationController(OrganizationService(db))


def provide_platform_admin_get_controller(db: MongoDBDependency) -> PlatformAdminController:
    return PlatformAdminController(OrganizationService(db))


def provide_support_get_controller(db: MongoDBDependency) -> SupportController:
    return SupportController(SupportService(db))


def provide_audit_get_controller(db: MongoDBDependency) -> AuditController:
    return AuditController(AuditService(db))


def provide_company_get_controller(db: MongoDBDependency) -> CompanyController:
    return CompanyController(CompanyService(db))


def provide_job_controller(db: MongoDBDependency) -> JobController:
    return JobController(JobService(db))


def provide_job_search_get_controller(db: MongoDBDependency) -> JobSearchController:
    return JobSearchController(JobSearchService(db))


def provide_application_controller(db: MongoDBDependency) -> ApplicationController:
    return ApplicationController(ApplicationService(db))


def provide_resume_controller(db: MongoDBDependency) -> ResumeController:
    return ResumeController(ResumeService(db))


def provide_candidate_selection_controller(db: MongoDBDependency) -> CandidateSelectionController:
    return CandidateSelectionController(CandidateSelectionService(db))


def provide_bias_audit_controller(db: MongoDBDependency) -> BiasAuditController:
    return BiasAuditController(BiasAuditService(db))


def provide_ats_get_controller(db: MongoDBDependency) -> ATSController:
    return ATSController(ATSService(db))


def provide_resume_builder_get_controller(db: MongoDBDependency) -> ResumeBuilderController:
    return ResumeBuilderController(ResumeBuilderService(db))


def provide_assessment_controller(db: MongoDBDependency) -> AssessmentController:
    return AssessmentController(AssessmentService(db))


def provide_interview_controller(db: MongoDBDependency) -> InterviewController:
    return InterviewController(InterviewService(db))


def provide_evaluation_controller(db: MongoDBDependency) -> EvaluationController:
    return EvaluationController(EvaluationService(db))


def provide_hiring_controller(db: MongoDBDependency) -> HiringController:
    return HiringController(HiringService(db))


def provide_notification_get_controller(db: MongoDBDependency) -> NotificationController:
    return NotificationController(NotificationService(db))


def provide_inference_admin_get_controller(db: MongoDBDependency) -> InferenceController:
    return InferenceController(InferenceService(db))


def provide_predictive_success_controller(db: MongoDBDependency) -> PredictiveSuccessController:
    return PredictiveSuccessController(PredictiveSuccessService(db))


def provide_career_coach_controller(db: MongoDBDependency) -> CareerCoachController:
    return CareerCoachController(CareerCoachService(db))


def provide_mock_interview_controller(db: MongoDBDependency) -> MockInterviewController:
    return MockInterviewController(MockInterviewService(db))


def provide_job_intelligence_controller(db: MongoDBDependency) -> JobIntelligenceController:
    return JobIntelligenceController(JobIntelligenceService(db))


def provide_knowledge_controller(db: MongoDBDependency) -> KnowledgeController:
    return KnowledgeController(KnowledgeService(db))


def provide_resume_intelligence_controller(db: MongoDBDependency) -> ResumeIntelligenceController:
    return ResumeIntelligenceController(ResumeIntelligenceService(db))


def provide_job_description_controller(db: MongoDBDependency) -> JobDescriptionController:
    return JobDescriptionController(JobDescriptionService(db))


def provide_workflow_controller(db: MongoDBDependency) -> WorkflowController:
    return WorkflowController(WorkflowService(db))


def provide_recruitment_email_controller(db: MongoDBDependency) -> RecruitmentEmailController:
    return RecruitmentEmailController(RecruitmentEmailService(db))


def provide_workforce_controller(db: MongoDBDependency) -> WorkforceController:
    return WorkforceController(WorkforceService(db))


def provide_monitoring_controller(db: MongoDBDependency) -> MonitoringController:
    return MonitoringController(MonitoringService(db))


def provide_department_controller(db: MongoDBDependency) -> DepartmentController:
    return DepartmentController(DepartmentService(db))


def provide_directory_controller(db: MongoDBDependency) -> DirectoryController:
    return DirectoryController(DirectoryService(db))
