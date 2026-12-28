"""Job intelligence contracts without undocumented market claims."""
from pydantic import BaseModel, ConfigDict, Field

class JobSkillInsight(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str
    title: str
    declared_skills: list[str]
    description_skills: list[str]
    mentioned_not_declared: list[str]
    declared_not_mentioned: list[str]
    suggestions: list[str]
    disclaimer: str = (
        "Skill mentions are lexical evidence only. A mention does not prove "
        "a mandatory requirement; a missing mention does not prove irrelevance."
    )

class SkillFrequency(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skill: str
    job_count: int = Field(ge=1)

class JobSkillSample(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sampled_jobs: int = Field(ge=0)
    available_jobs: int = Field(ge=0)
    truncated: bool
    skills: list[SkillFrequency]
    disclaimer: str = (
        "Frequency among a bounded sample of currently published TalentX jobs; "
        "not a labor-market trend or a forecast."
    )

class CandidateJobSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str
    title: str
    company_name: str
    skills_matched: list[str]
    related_skills: list[str]
    skills_not_documented: list[str]
    documented_coverage: float = Field(ge=0, le=1)

class CandidateJobSuggestions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resume_id: str
    sampled_jobs: int = Field(ge=0)
    available_jobs: int = Field(ge=0)
    suggestions: list[CandidateJobSuggestion]
    disclaimer: str = (
        "Personalized from documented skills in your own resume, not a hiring "
        "prediction. Missing resume evidence does not establish lack of ability."
    )
