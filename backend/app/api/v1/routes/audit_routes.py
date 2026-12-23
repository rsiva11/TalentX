"""Read-only security audit API for verified TalentX platform administrators."""
from typing import Annotated 

from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.audit_schema import SecurityAuditItem
from app.schemas.response import SuccessResponse
from app.controllers.audit_controller import AuditController
from app.services.audit_service import AuditService
from app.utils.responses import success_response

router = APIRouter(prefix="/platform/security", tags=["Platform Security"])
bearer = HTTPBearer(auto_error=False)

def get_controller(db: MongoDBDependency) -> AuditController:
    return AuditController(AuditService(db))


Control = Annotated[AuditController, Depends(get_controller)]



@router.get("/audit", response_model=SuccessResponse[list[SecurityAuditItem]])
async def list_auth_audit(
    control: Control,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
):
    if credentials is None:
        raise UnauthorizedException()
    records = await control.list_events(
        credentials.credentials, limit=limit, offset=offset,
    )
    return success_response(records, "Security audit history retrieved")
