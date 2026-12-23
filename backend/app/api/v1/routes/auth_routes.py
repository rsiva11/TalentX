"""Login and verified account endpoints; no public user creation."""
from typing import Annotated
 
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.auth_controller import AuthController
from app.core.exceptions import UnauthorizedException
from app.dependencies import MongoDBDependency, RedisDependency
from app.schemas.auth_schema import AccessTokenResponse, CurrentUserResponse, LoginRequest, RefreshTokenRequest, LogoutResponse
from app.schemas.response import SuccessResponse
from app.schemas.password_reset_schema import (ForgotPasswordRequest, ResetPasswordRequest, ForgotPasswordResponse, ResetPasswordResponse)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)


def get_auth_controller(db: MongoDBDependency, redis: RedisDependency) -> AuthController:
    return AuthController(AuthService(db, redis))


AuthControllerDependency = Annotated[AuthController, Depends(get_auth_controller)]


@router.post("/login", response_model=SuccessResponse[AccessTokenResponse])
async def login(request: LoginRequest, controller: AuthControllerDependency):
    return await controller.login(request)


@router.post("/refresh", response_model=SuccessResponse[AccessTokenResponse])
async def refresh(request: RefreshTokenRequest, controller: AuthControllerDependency):
    return await controller.refresh(request)


@router.post("/logout", response_model=SuccessResponse[LogoutResponse])
async def logout(request: RefreshTokenRequest, controller: AuthControllerDependency):
    return await controller.logout(request)


@router.post("/forgot-password", response_model=SuccessResponse[ForgotPasswordResponse])
async def forgot_password(request: ForgotPasswordRequest, controller: AuthControllerDependency):
    return await controller.forgot_password(request)


@router.post("/reset-password", response_model=SuccessResponse[ResetPasswordResponse])
async def reset_password(request: ResetPasswordRequest, controller: AuthControllerDependency):
    return await controller.reset_password(request)


@router.get("/me", response_model=SuccessResponse[CurrentUserResponse])
async def me(
    controller: AuthControllerDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials is None:
        raise UnauthorizedException()
    return await controller.me(credentials.credentials)
