"""Private resume intelligence chatbot contracts."""
from typing import Literal
from pydantic import BaseModel, Field
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString
from app.schemas.ats_schema import ATSResult
from app.agents.career_coach.schemas import CareerPlan


class ResumeChatRequest(BaseRequest):
    question: str = Field(min_length=3, max_length=1000)
    job_id: ObjectIdString | None = None


class ResumeChatResponse(BaseResponse):
    resume_id: ObjectIdString
    job_id: ObjectIdString | None
    topic: Literal["ats", "upskilling", "resume_building", "general"]
    answer: str
    ats_report: ATSResult | None = None
    learning_plan: CareerPlan | None = None
    suggestions: list[str] = Field(default_factory=list)
    advisory_only: bool = True
    disclaimer: str = (
        "ATS readiness is an explainable checklist, not an employer ATS score. "
        "Only add truthful resume claims; missing resume evidence does not prove a skill gap."
    )
