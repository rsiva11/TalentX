"""Hiring API controller, with service-owned authorization."""
from app.services.hiring_service import HiringService 


class HiringController:
    def __init__(self, service: HiringService):
        self.service = service
