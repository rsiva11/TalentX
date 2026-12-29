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
