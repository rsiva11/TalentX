"""Strict AI-drafted MCQ contracts; answer keys remain private."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.schemas.common_schema import BaseRequest, ObjectIdString

class QuestionGenerationRequest(BaseRequest):
    job_id: ObjectIdString
    count: int = Field(default=5, ge=1, le=10)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"

class GeneratedMCQ(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    prompt: str = Field(min_length=12, max_length=1000)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=12, max_length=800)

    @model_validator(mode="after")
    def check_options(self):
        if any(not option.strip() or len(option) > 300 for option in self.options):
            raise ValueError("All options must be nonblank and at most 300 characters")
        if len({option.strip().casefold() for option in self.options}) != 4:
            raise ValueError("Options must be distinct")
        return self

class GeneratedQuestionSet(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    questions: list[GeneratedMCQ] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def check_unique(self):
        prompts = [q.prompt.strip().casefold() for q in self.questions]
        if len(set(prompts)) != len(prompts):
            raise ValueError("Duplicate generated questions")
        return self
