"""Conservative whole-token evidence extraction from untrusted job text."""
import re
from app.agents.job_intelligence.prompts import SKILL_ALIASES

def extract_job_skills(text: str) -> list[str]:
    if not isinstance(text, str) or len(text) > 12000:
        raise ValueError("Job description must be at most 12000 characters")
    found = []
    for canonical, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            # Prevent matching Java inside JavaScript or SQL inside NoSQL.
            pattern = r"(?<![\w])" + re.escape(alias) + r"(?![\w])"
            if re.search(pattern, text, flags=re.IGNORECASE):
                found.append(canonical)
                break
    return found
