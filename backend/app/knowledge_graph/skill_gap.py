"""Pure gap analysis; related skill does not establish proficiency."""
from app.knowledge_graph.skill_matching import match_skill, normalize_skill


def classify_requirements(required: list[str], evidence: list[str]):
    result = []
    seen = set()
    for skill in required:
        key = normalize_skill(skill)
        if not key or key in seen:
            continue
        seen.add(key)
        matched, relationship = match_skill(skill, evidence)
        result.append((skill, matched, relationship))
    return result
