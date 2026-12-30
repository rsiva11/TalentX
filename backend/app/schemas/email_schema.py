"""Human-authorized recruitment communication contracts."""
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Identifier = Annotated[str, StringConstraints(pattern=r"^[0-9a-fA-F]{24}$")]


class EmailKind(StrEnum):
    ASSESSMENT = "assessment_invitation"
    APPLICATION = "application_status"
    OFFER = "offer_letter"


class EmailApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: EmailKind
    application_id: Identifier
    resource_id: Identifier | None = None
    workflow_id: str | None = Field(default=None, max_length=36)
    approved: bool


class OfferApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    letter: str = Field(min_length=20, max_length=12000)
    approved: bool
