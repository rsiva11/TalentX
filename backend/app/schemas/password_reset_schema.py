"""Password reset requests deliberately avoid account enumeration.""" 
from typing import Literal

from pydantic import EmailStr, Field
from app.schemas.common_schema import BaseRequest, BaseResponse


class ForgotPasswordRequest(BaseRequest):
    email: EmailStr


class ResetPasswordRequest(BaseRequest):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=12, max_length=1024)


class ForgotPasswordResponse(BaseResponse):
    status: Literal["accepted"] = "accepted"


class ResetPasswordResponse(BaseResponse):
    status: Literal["reset"] = "reset"
