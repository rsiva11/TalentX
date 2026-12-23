"""Allowlisted immutable prompt filenames. New revisions must add a new version."""
from dataclasses import dataclass

PROMPTS = {
    "resume_feedback": frozenset({"v1"}),
    "interview_practice": frozenset({"v1"}),
    "job_explanation": frozenset({"v1"}),
    "json_extraction": frozenset({"v1"}),
}


@dataclass(frozen=True)
class PromptRef:
    name: str
    version: str

    def __post_init__(self):
        if self.name not in PROMPTS or self.version not in PROMPTS[self.name]:
            raise ValueError("Unknown prompt or unsupported prompt version")

    @property
    def filename(self) -> str:
        return f"templates/{self.version}/{self.name}.jinja2"
