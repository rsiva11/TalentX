"""Candidate-owned PDF/DOCX resume metadata and extraction contracts.""" 
from datetime import datetime
from typing import Literal

from pydantic import Field

from app.schemas.common_schema import BaseResponse, ObjectIdString


class ResumeResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    candidate_id: ObjectIdString
    filename: str
    content_type: Literal[
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    size_bytes: int
    sha256: str
    extracted_text: str
    extraction_status: Literal["extracted", "no_text"]
    created_at: datetime
    updated_at: datetime


class ResumeListResponse(BaseResponse):
    resumes: list[ResumeResponse]
    total: int
    limit: int
    offset: int
