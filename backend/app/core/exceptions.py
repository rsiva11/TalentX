from typing import Any

 
class TalentXException(Exception):
    def __init__(self, message: str, code: str = "APPLICATION_ERROR",
                 status_code: int = 400, details: Any = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details

class BadRequestException(TalentXException):
    def __init__(self, message: str = "Invalid request"):
        super().__init__(message, "BAD_REQUEST", 400)


class UnauthorizedException(TalentXException):
    def __init__(self, message: str = "Authentication required"):
        super().__init__(message, "UNAUTHORIZED", 401)


class ForbiddenException(TalentXException):
    def __init__(self, message: str = "Access denied"):
        super().__init__(message, "FORBIDDEN", 403)


class NotFoundException(TalentXException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, "RESOURCE_NOT_FOUND", 404)


class ConflictException(TalentXException):
    def __init__(self, message: str = "Resource already exists"):
        super().__init__(message, "RESOURCE_CONFLICT", 409)


class ValidationException(TalentXException):
    def __init__(self, message: str = "Validation failed", details: Any = None):
        super().__init__(message, "VALIDATION_ERROR", 422, details)


class RateLimitException(TalentXException):
    def __init__(self, message: str = "Too many requests"):
        super().__init__(message, "RATE_LIMIT_EXCEEDED", 429)


class InternalServerException(TalentXException):
    def __init__(self):
        super().__init__("Internal server error", "INTERNAL_SERVER_ERROR", 500)


class ServiceUnavailableException(TalentXException):
    def __init__(self, message: str = "Service temporarily unavailable"):
        super().__init__(message, "SERVICE_UNAVAILABLE", 503)

