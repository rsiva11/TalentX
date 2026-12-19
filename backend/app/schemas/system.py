from typing import Literal

from pydantic import BaseModel, ConfigDict


class SystemInfoResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    application: str
    version: str
    api_version: str
    status: Literal["running"]