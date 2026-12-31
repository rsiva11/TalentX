import unittest
from datetime import datetime, timezone
from bson import ObjectId
from app.core.exceptions import ConflictException, ForbiddenException
from app.guardrails.recruitment.human_approval_guard import (
    require_independent_reviewer, require_bound_interview, require_final_approval, require_reason,
)


class HumanApprovalTests(unittest.TestCase):
    def test_independent_actor(self):
        hr, admin = ObjectId(), ObjectId()
        record = {"recommended_by": hr, "status": "pending_approval"}
        require_independent_reviewer(record, admin)
        for actor in (hr, None, str(admin)):
            with self.assertRaises(ForbiddenException):
                require_independent_reviewer(record, actor)

    def test_offer_requires_complete_independent_approval(self):
        record = {"status": "approved", "recommended_by": ObjectId(),
                  "decided_by": ObjectId(), "decided_at": datetime.now(timezone.utc),
                  "justification": "Verified technical work sample.",
                  "decision_reason": "Reviewed interview and job requirements."}
        require_final_approval(record)
        for change in ({"decided_by": record["recommended_by"]}, {"decided_at": None},
                       {"status": "pending_approval"}):
            with self.assertRaises(ConflictException):
                require_final_approval({**record, **change})

    def test_bound_interview(self):
        application = {key: ObjectId() for key in ("_id", "tenant_id", "job_id", "candidate_id")}
        interview = {**application, "application_id": application["_id"], "status": "completed",
                     "feedback": {"recommendation": "proceed"}}
        require_bound_interview(application, interview)
        with self.assertRaises(ConflictException):
            require_bound_interview(application, {**interview, "candidate_id": ObjectId()})

    def test_rejection_requires_reason(self):
        for reason in (None, "", "short"):
            with self.assertRaises(ConflictException):
                require_reason(reason)
