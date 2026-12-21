"""Authentication transport controller."""
from app.schemas.auth_schema import AccessTokenResponse, CurrentUserResponse, LoginRequest
from app.schemas.response import SuccessResponse
from app.services.auth_service import AuthService
from app.utils.responses import success_response


class AuthController:
    def __init__(self, service: AuthService):
        self.service = service

    async def login(self, request: LoginRequest) -> SuccessResponse[AccessTokenResponse]:
        data = await self.service.login(request.email, request.password)
        return success_response(data, "Login successful")

    async def me(self, token: str) -> SuccessResponse[CurrentUserResponse]:
        data = await self.service.current_user(token)
        return success_response(data, "Current account retrieved")
