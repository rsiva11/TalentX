"""Versioned deterministic audit policy; untrusted resumes never issue instructions."""
AUDIT_POLICY_VERSION = "resume-match-evidence-audit-v1"
# Five percentage points of the combined score, not five percent relative.
SCORE_DELTA_REVIEW_THRESHOLD = 0.05
