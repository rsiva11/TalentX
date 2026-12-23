"""Authentication transport controller.""" 
from app.schemas.auth_schema import AccessTokenResponse, CurrentUserResponse, LoginRequest, LogoutResponse, RefreshTokenRequest
from app.schemas.response import SuccessResponse
from app.schemas.password_reset_schema import (ForgotPasswordRequest, ResetPasswordRequest, ForgotPasswordResponse, ResetPasswordResponse)
from app.services.auth_service import AuthService
from app.utils.responses import success_response


class AuthController:
    def __init__(self, service: AuthService):
        self.service = service

    async def login(self, request: LoginRequest) -> SuccessResponse[AccessTokenResponse]:
        data = await self.service.login(request.email, request.password)
        return success_response(data, "Login successful")

    async def refresh(self, request: RefreshTokenRequest) -> SuccessResponse[AccessTokenResponse]:
        data = await self.service.refresh(request.refresh_token)
        return success_response(data, "Tokens refreshed")

    async def logout(self, request: RefreshTokenRequest) -> SuccessResponse[LogoutResponse]:
        await self.service.logout(request.refresh_token)
        return success_response(LogoutResponse(), "Refresh session revoked")

    async def forgot_password(self, request: ForgotPasswordRequest) -> SuccessResponse[ForgotPasswordResponse]:
        await self.service.request_password_reset(str(request.email))
        return success_response(ForgotPasswordResponse(), "If the account exists, a reset email will be sent")

    async def reset_password(self, request: ResetPasswordRequest) -> SuccessResponse[ResetPasswordResponse]:
        await self.service.reset_password(request.token, request.new_password)
        return success_response(ResetPasswordResponse(), "Password successfully updated")

    async def me(self, token: str) -> SuccessResponse[CurrentUserResponse]:
        data = await self.service.current_user(token)
        return success_response(data, "Current account retrieved")
