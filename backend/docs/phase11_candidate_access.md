# Step 124 — Candidate data access restrictions

Candidate-only services share a deny-by-default account check: signed access
claims, active verified candidate account, no platform role and current
password version. Existing API middleware additionally checks the live Redis
session. Candidate selectors in private profile/resume/draft/mock interview,
application, assessment and interview repositories require typed ObjectIds,
not user-provided Mongo query operators. Profile and draft updates cannot
rewrite ownership via extra fields. Resume and photo deletion checks owner
metadata before deleting GridFS data. Platform support cannot access tickets
with a company tenant, even when legacy destination metadata is missing.

Existing recruiter/company-admin access remains limited to organization
application, assessment and interview records by tenant RBAC. Candidate
private resume files, profile photos, draft resumes, mock interviews and
advisory reports are not granted to recruiters or platform supporters.
This is application-level authorization, not database-level row security;
trusted internal repository callers still need authenticated actor context.
API middleware remains the live session boundary, and direct internal calls
are not independently Redis-session checked. No public API contract or
database migration is required. Legacy inconsistent file ownership is not
automatically repaired; deletion skips unmatched file metadata.

Run: python -m unittest discover -s tests -p "test_phase11_candidate_access.py" -v
