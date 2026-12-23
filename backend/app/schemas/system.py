from typing import Literal 

from app.schemas.common_schema import BaseResponse


class SystemInfoResponse(BaseResponse):
    application: str
    version: str
    api_version: str
    status: Literal["running"]
