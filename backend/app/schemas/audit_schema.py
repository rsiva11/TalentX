"""Limited security audit records exposed only to platform administrators."""
from datetime import datetime
from pydantic import Field
from app.schemas.common_schema import BaseResponse, ObjectIdString
 

class SecurityAuditItem(BaseResponse):
    id: ObjectIdString
    event: str = Field(max_length=80)
    actor_id: ObjectIdString | None = None
    target_id: ObjectIdString | None = None
    tenant_id: ObjectIdString | None = None
    occurred_at: datetime
