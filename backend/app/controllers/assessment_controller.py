"""Assessment controller delegates all authorization to service."""
from app.services.assessment_service import AssessmentService


class AssessmentController:
    def __init__(self, service: AssessmentService):
        self.service = service
 