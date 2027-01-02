import unittest
from app.agents.interview_assistant.schemas import MockInterviewSession, MockInterviewTurn
from app.agents.interview_assistant.practice_feedback import practice_feedback

class PracticeFeedbackTests(unittest.TestCase):
    def test_private_non_scoring_guidance(self):
        view = MockInterviewSession(id="a"*24, job_id="b"*24, job_title="Engineer",
            status="completed", question_count=2, turns=[
                MockInterviewTurn(number=0, question="Explain your approach", answer="A short answer")])
        result = practice_feedback(view)
        self.assertEqual(result.turns[0].word_count, 3)
        self.assertNotIn("answer", result.turns[0].model_dump())
        self.assertNotIn("score", result.model_dump())
