"""Standard-library-only checks for the Phase 7 agent package layout."""
from pathlib import Path
import ast
import unittest

AGENTS = Path(__file__).resolve().parents[1] / "app" / "agents"
PACKAGES = (
    "resume_processing", "candidate_selection", "bias_audit",
    "questionnaire_preparation", "debate_panel", "predictive_success",
    "career_coach", "interview_assistant", "job_intelligence",
    "knowledge_assistant", "resume_intelligence",
)


class Phase7AgentStructureTests(unittest.TestCase):
    def test_agent_packages_have_isolated_files(self):
        for name in PACKAGES:
            with self.subTest(agent=name):
                folder = AGENTS / name
                for filename in ("__init__.py", "agent.py", "prompts.py", "schemas.py"):
                    path = folder / filename
                    self.assertTrue(path.is_file(), str(path))
                    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_debate_evaluator_modules_preserved(self):
        for filename in ("technical_evaluator.py", "collaboration_evaluator.py",
                         "skeptical_auditor.py", "moderator.py"):
            self.assertTrue((AGENTS / "debate_panel" / filename).is_file())

    def test_no_legacy_flat_agent_modules(self):
        self.assertFalse([p for p in AGENTS.glob("*_agent.py") if p.name != "base_agent.py"])


if __name__ == "__main__":
    unittest.main()
