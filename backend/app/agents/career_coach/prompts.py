"""Deterministic learning templates avoid fabricated links and course claims."""
PLAN_POLICY_VERSION = "candidate-career-plan-v1"


def action_for_skill(skill: str, *, related: bool) -> tuple[str, str]:
    if related:
        return (
            f"Compare {skill} with the related technology you know; build a small "
            "working example and document the differences.",
            "A working example with a written comparison and tests.",
        )
    return (
        f"Study the core concepts of {skill}, then build a small practical project "
        "that demonstrates the job-relevant use case.",
        "A documented, reproducible project with tests or a clear demonstration.",
    )
