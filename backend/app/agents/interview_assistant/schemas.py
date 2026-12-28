"""Candidate-owned mock interview contracts; never a recruitment verdict."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString

class MockInterviewStart(BaseRequest):
    job_id: ObjectIdString
    question_count: int = Field(default=3, ge=2, le=5)

class MockInterviewQuestions(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    questions: list[str] = Field(min_length=2, max_length=5)

    @model_validator(mode="after")
    def validate_questions(self):
        if any(not q.strip() or len(q) > 450 or len(q) < 15 for q in self.questions):
            raise ValueError("Questions must have 15-450 nonblank characters")
        if len({q.strip().casefold() for q in self.questions}) != len(self.questions):
            raise ValueError("Duplicate interview questions")
        return self

class MockInterviewAnswer(BaseRequest):
    answer: str = Field(min_length=1, max_length=4000)

class MockInterviewTurn(BaseResponse):
    number: int
    question: str
    answer: str

class MockInterviewSession(BaseResponse):
    id: ObjectIdString
    job_id: ObjectIdString
    job_title: str
    status: Literal["active", "completed"]
    current_question: int | None = None
    question_count: int
    question: str | None = None
    turns: list[MockInterviewTurn] = Field(default_factory=list)
    advisory_only: bool = True
    notice: str = ("Private interview practice only; no candidate evaluation, "
                   "hiring score or official HR interview status is produced.")
