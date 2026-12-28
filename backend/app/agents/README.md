# TalentX agents (Phase 7 scaffold)

Each agent owns its `agent.py` (coordination), `prompts.py` (prompt templates), and `schemas.py` (validated contracts). `__init__.py` declares the Python package. Shared agent interfaces, context, registry, and cross-agent schemas remain in the parent package.

## Original seven agents

1. `resume_processing/`: structured extraction, embeddings, and evidence.
2. `candidate_selection/`: semantic retrieval, NetworkX relationships, and explainable ranking.
3. `bias_audit/`: blind screening, counterfactuals, fairness checks, and human escalation.
4. `questionnaire_preparation/`: role-specific interview questions.
5. `debate_panel/`: technical, collaboration, skeptical, and moderator roles.
6. `predictive_success/`: experimental research only; synthetic training data is not production decision evidence.
7. `career_coach/`: skill gaps, learning paths, and development guidance.

Additional existing planned agents: `interview_assistant/`, `job_intelligence/`, `knowledge_assistant/`, and `resume_intelligence/`.

Existing evaluator placeholders remain directly in `debate_panel/` pending implementation. Agent packages must not implement direct hiring decisions; the system requires human oversight and tenant-scoped authorization. These files are structural placeholders, **not production-ready implementations**.
