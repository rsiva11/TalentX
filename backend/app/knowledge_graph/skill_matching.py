"""Deterministic, narrow skill relation graph; no learned protected-attribute proxies.

Only explicitly listed related skills count. Graph relations are advisory and
must be reviewed before use in recruitment decisions.
"""
from functools import lru_cache

# Undirected domain relationships; NOT equivalence or proof of proficiency.
RELATED_SKILLS = (
    ("python", "django"), ("python", "flask"), ("python", "fastapi"),
    ("javascript", "typescript"), ("javascript", "react"),
    ("javascript", "node.js"), ("sql", "postgresql"),
    ("sql", "mysql"), ("docker", "kubernetes"),
    ("aws", "amazon ec2"), ("machine learning", "scikit-learn"),
)


def normalize_skill(value: str) -> str:
    return " ".join(value.casefold().strip().split())


@lru_cache(maxsize=1)
def skill_graph():
    try:
        import networkx as nx
    except ImportError as exc:
        raise RuntimeError("Install networkx from requirements-inference.txt") from exc
    graph = nx.Graph()
    graph.add_edges_from(RELATED_SKILLS)
    return graph


def match_skill(required: str, candidate_skills: list[str]) -> tuple[str | None, str]:
    required_key = normalize_skill(required)
    for skill in candidate_skills:
        if normalize_skill(skill) == required_key:
            return skill, "direct"
    graph = skill_graph()
    for skill in candidate_skills:
        candidate_key = normalize_skill(skill)
        if graph.has_edge(required_key, candidate_key):
            return skill, "related"
    return None, "missing"
