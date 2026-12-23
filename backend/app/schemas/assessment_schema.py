"""Recruitment MCQ assessment contracts with strict answer-key separation."""
from datetime import datetime
from enum import StrEnum 

from pydantic import Field, model_validator

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class AssessmentStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class AssessmentQuestionCreate(BaseRequest):
    prompt: str = Field(min_length=8, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0, le=5)
    points: int = Field(default=1, ge=1, le=20)

    @model_validator(mode="after")
    def check_options(self):
        if self.correct_index >= len(self.options):
            raise ValueError("Correct answer index is outside options")
        if any(not option.strip() or len(option) > 500 for option in self.options):
            raise ValueError("Each option must contain 1-500 characters")
        if len({option.strip().casefold() for option in self.options}) != len(self.options):
            raise ValueError("Question options must be distinct")
        return self


class AssessmentCreate(BaseRequest):
    job_id: ObjectIdString
    title: str = Field(min_length=3, max_length=160)
    instructions: str = Field(default="", max_length=3000)
    questions: list[AssessmentQuestionCreate] = Field(min_length=1, max_length=50)


class AssessmentQuestionPublic(BaseResponse):
    number: int
    prompt: str
    options: list[str]
    points: int


class AssessmentPublic(BaseResponse):
    id: ObjectIdString
    job_id: ObjectIdString
    title: str
    instructions: str
    status: AssessmentStatus
    questions: list[AssessmentQuestionPublic]
    total_points: int


class AssessmentManagement(AssessmentPublic):
    answer_key: list[int]


class AnswerItem(BaseRequest):
    number: int = Field(ge=0, le=49)
    selected_index: int = Field(ge=0, le=5)


class AssessmentSubmission(BaseRequest):
    answers: list[AnswerItem] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def check_unique(self):
        nums = [item.number for item in self.answers]
        if len(nums) != len(set(nums)):
            raise ValueError("Duplicate question numbers")
        return self


class AssessmentAttemptResponse(BaseResponse):
    id: ObjectIdString
    assessment_id: ObjectIdString
    application_id: ObjectIdString
    candidate_id: ObjectIdString
    score: int
    total_points: int
    submitted_at: datetime


class AssessmentAttemptList(BaseResponse):
    attempts: list[AssessmentAttemptResponse]
    total: int
    limit: int
    offset: int
