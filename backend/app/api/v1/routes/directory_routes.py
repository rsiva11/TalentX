from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.api.v1.controller_dependencies import provide_directory_controller
from app.controllers.directory_controller import DirectoryController
from app.core.exceptions import UnauthorizedException
from app.schemas.directory_schema import CompanyDirectoryPage, UserDirectoryPage
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/platform/directory", tags=["Platform Directory"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

Token = Annotated[str, Depends(token)]
Control = Annotated[DirectoryController, Depends(provide_directory_controller)]

@router.get("/companies", response_model=SuccessResponse[CompanyDirectoryPage])
async def companies(access: Token, control: Control, q: str = Query("", max_length=120),
                    status: Literal["pending", "approved", "rejected"] | None = None,
                    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return await control.companies(access, q, status, limit, offset)

@router.get("/users", response_model=SuccessResponse[UserDirectoryPage])
async def users(access: Token, control: Control, q: str = Query("", max_length=120),
                account_type: Literal["candidate", "hr", "organization_admin", "organization_supporter", "platform_admin", "supporter"] | None = None,
                limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return await control.users(access, q, account_type, limit, offset)
