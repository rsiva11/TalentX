"""Grounded chatbot: never invent skill evidence or change resume contents."""
from app.agents.resume_intelligence.prompts import BUILDING_TIPS, classify_topic
from app.agents.resume_intelligence.schemas import ResumeChatResponse

from app.observability.agent_metrics import monitor_agent



class ResumeIntelligenceAgent:
    @staticmethod
    @monitor_agent("resume_intelligence")
    def reply(question: str, *, resume_id: str, job_id: str | None,
              ats, career_plan=None) -> ResumeChatResponse:
        topic = classify_topic(question)
        suggestions = []
        if topic == "upskilling":
            if career_plan is not None:
                suggestions = [
                    f"{item.skill}: {item.activity} Evidence of progress: {item.evidence_of_progress}"
                    for item in career_plan.actions[:8]
                ]
                if not suggestions:
                    suggestions = [
                        "Your target job's required skills are documented in your resume. "
                        "Practice explaining them through real projects and evidence."
                    ]
                answer = (
                    "Here is a job-specific learning roadmap based on skills documented in "
                    "your resume. A missing mention is not proof you lack a skill."
                )
            else:
                suggestions = [
                    "Choose a published target job so I can compare its required skills with your processed resume.",
                    "Build a small, testable project in a skill you want to strengthen and document what you learned.",
                    "Record a verifiable example of each skill before adding it to your resume.",
                ]
                answer = "I can help with upskilling. Choose a target job for a personalized gap analysis."
        elif topic == "resume_building":
            answer = (
                "For an ATS-friendly resume, focus on readable formatting and truthful "
                "job-relevant evidence. You can use the TalentX Resume Builder."
            )
            suggestions = list(BUILDING_TIPS)
            suggestions.extend(s.message for s in ats.suggestions[:5])
        elif topic == "ats":
            answer = (
                f"Your TalentX heuristic ATS-readiness score is {ats.score}/100. "
                "It checks visible sections, contacts, content, text extractability and "
                "job-skill mentions when a target job is provided. "
                "It is not an employer's ATS ranking."
            )
            suggestions = [s.message for s in ats.suggestions[:10]]
            if not suggestions:
                suggestions = ["Keep your resume accurate and tailored to each relevant role."]
        else:
            answer = (
                f"I can help improve your resume. Current checklist-based ATS readiness: "
                f"{ats.score}/100. Ask about ATS scoring, formatting, resume building, "
                "or upskilling for a published job."
            )
            suggestions = [s.message for s in ats.suggestions[:5]] or list(BUILDING_TIPS[:2])
        return ResumeChatResponse(
            resume_id=resume_id, job_id=job_id, topic=topic,
            answer=answer, suggestions=suggestions,
            ats_report=ats if topic in ("ats", "general") else None,
            learning_plan=career_plan if topic == "upskilling" else None,
        )
