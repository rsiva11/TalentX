"""Private, non-scoring practice guidance based on the completed transcript."""
from app.agents.interview_assistant.schemas import MockInterviewSession
from app.schemas.common_schema import BaseResponse

class PracticeTurnFeedback(BaseResponse):
    number: int
    question: str
    word_count: int
    suggestions: list[str]

class PracticeFeedback(BaseResponse):
    turns: list[PracticeTurnFeedback]
    notice: str = ("Private practice guidance based on answer length and structure only. "
                   "It does not assess accuracy, ability, suitability or hiring outcomes.")

def practice_feedback(session: MockInterviewSession) -> PracticeFeedback:
    turns = []
    for turn in session.turns:
        count = len(turn.answer.split())
        suggestions = ["Check that your answer directly addresses the question.",
                       "Where relevant, explain your approach with a truthful example and its outcome."]
        if count < 20:
            suggestions.append("Consider adding context or explaining your reasoning if the question calls for it.")
        elif count > 250:
            suggestions.append("Consider a concise summary of the main point before adding details.")
        turns.append(PracticeTurnFeedback(number=turn.number, question=turn.question,
                                         word_count=count, suggestions=suggestions))
    return PracticeFeedback(turns=turns)
