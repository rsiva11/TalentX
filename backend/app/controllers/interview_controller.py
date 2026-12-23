"""Interview API controller."""
from app.services.interview_service import InterviewService

 
class InterviewController:
    def __init__(self, service: InterviewService):
        self.service = service
