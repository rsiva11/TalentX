import unittest

from app.agents.debate_panel.schemas import PanelEvidence
from app.agents.debate_panel.technical_evaluator import evaluate_technical
from app.agents.debate_panel.collaboration_evaluator import evaluate_collaboration
from app.agents.debate_panel.skeptical_auditor import audit_reports
from app.agents.debate_panel.moderator import moderate
from app.core.exceptions import BadRequestException
from app.guardrails.output.bias_guard import require_job_related_reason


class FairnessTests(unittest.TestCase):
    def test_explicit_criteria_withheld(self):
        evidence = PanelEvidence(application_id="app", job_id="job",
            required_skills=["Python", "female only"], assessment_scores=[("test", 5, 10)])
        technical = evaluate_technical(evidence)
        self.assertEqual(technical.status, "review_required")
        self.assertNotIn("female only", technical.model_dump_json())
        collaboration = evaluate_collaboration(evidence)
        report = moderate("app", "job", technical, collaboration,
                          audit_reports(technical, collaboration))
        self.assertTrue(report.review_required)
        self.assertTrue(report.advisory_only)
        self.assertTrue(any("Fairness checkpoint" in q for q in report.unresolved_questions))

    def test_reason_screen(self):
        for text in ("Must be male", "Female only", "Too old for the team"):
            with self.assertRaises(BadRequestException):
                require_job_related_reason(text)
        require_job_related_reason("Verified Python assessment and relevant work sample.")
