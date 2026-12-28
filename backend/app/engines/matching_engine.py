"""Pure deterministic skills scoring; no database, authentication, or LLM I/O."""
from app.agents.candidate_selection.prompts import (
    DIRECT_WEIGHT, GRAPH_WEIGHT, RELATED_WEIGHT, SEMANTIC_WEIGHT,
)
from app.agents.candidate_selection.schemas import MatchPreview, SkillMatch
from app.knowledge_graph.skill_matching import match_skill


def score_match(job_id: str, resume_id: str, required_skills: list[str],
                candidate_skills: list[str], semantic_score: float) -> MatchPreview:
    if not 0 <= semantic_score <= 1:
        raise ValueError("Semantic similarity must be normalized to 0..1")
    matches = []
    credit = 0.0
    for required in required_skills:
        matched, relationship = match_skill(required, candidate_skills)
        matches.append(SkillMatch(
            required_skill=required, matched_skill=matched, relationship=relationship,
        ))
        credit += {"direct": DIRECT_WEIGHT, "related": RELATED_WEIGHT,
                   "missing": 0.0}[relationship]
    # An empty required-skills list cannot establish fit.
    graph_score = credit / len(required_skills) if required_skills else 0.0
    combined = (SEMANTIC_WEIGHT * semantic_score + GRAPH_WEIGHT * graph_score
                if required_skills else 0.0)
    return MatchPreview(
        job_id=job_id, resume_id=resume_id,
        semantic_score=round(semantic_score, 4),
        graph_score=round(graph_score, 4),
        combined_score=round(combined, 4),
        matches=matches,
        missing_skills=[match.required_skill for match in matches
                        if match.relationship == "missing"],
    )
