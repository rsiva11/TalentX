"""Admin-only grounded KB question answering, not applicant document retrieval."""
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.common_schema import BaseRequest, ObjectIdString

class KnowledgeCreate(BaseRequest):
    title: str = Field(min_length=3, max_length=160)
    content: str = Field(min_length=30, max_length=6000)

class KnowledgeQuestion(BaseRequest):
    question: str = Field(min_length=5, max_length=1000)

class KnowledgeDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: ObjectIdString
    title: str
    status: str

class KnowledgeCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: ObjectIdString
    title: str
    excerpt: str = Field(max_length=1200)

class KnowledgeAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str
    grounded: bool
    citations: list[KnowledgeCitation] = Field(default_factory=list)
    notice: str = ("Answers are generated from the current platform-admin knowledge base. "
                   "Confirm important details against the cited excerpts.")

class GroundedDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    answer: str = Field(min_length=1, max_length=1500)
    supported: bool
