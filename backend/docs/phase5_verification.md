# TalentX Phase 5 verification

Scope: steps 45-58. These are **code-level implementations**, not a
claim that MongoDB/Redis/SMTP end-to-end integration is proven.

| Step | Domain | Evidence |
| --- | --- | --- |
| 45 | Candidate profile CRUD | Candidate routes, profile controller/service/repository |
| 46 | Company recruitment profile and HR access | Organization-scoped company profile and invitation-only recruiter onboarding |
| 47 | Job lifecycle | Job routes, controller, service/repository |
| 48 | Job discovery | Published-only job search repository |
| 49 | Job application | Candidate-only submission service/repository |
| 50 | Application status | Tenant HR review and candidate notification |
| 51 | PDF/DOCX upload/extraction | Resume service, extraction service, GridFS |
| 52 | Resume builder/templates | Builder service, rendering engine, draft repository |
| 53 | ATS readiness | Heuristic engine, candidate ownership, published job lookup |
| 54 | Skills/education/experience | Candidate profile Pydantic fields, validated PATCH |
| 55 | Assessments | HR assessment management and candidate answer submission |
| 56 | Interviews | Time-bounded invitations, check-in, feedback |
| 57 | Hiring approvals | Shortlisting -> HR recommendation -> company admin decision |
| 58 | Notifications/support | Recipient-scoped notifications and support ticket lifecycles |

## Checks runnable without infrastructure

From `backend/`:

```bash
python -m compileall -q app tests
python -m unittest discover -s tests -p "test_phase5_*.py" -v
```

These checks cover syntax, declared endpoints, profile schema sections,
route/controller separation, and exclusion of employee-management endpoints.

## Live-system acceptance checks required before sign-off

Run against a **non-production** MongoDB replica set, Redis, test SMTP
mailbox, and isolated candidate/company/HR/supporter accounts:

1. Run all migrations and start Uvicorn; check OpenAPI generation and readiness.
2. Candidate: register/verify/login, create/update/read/delete profile; modify
   skills, education, experience and upload/change profile picture.
3. Company admin: approve/register/activate company; update recruitment profile;
   invite HR recruiters and manage their invitation lifecycle. Verify a different
   organization cannot access the company's recruitment information or HR invites.
4. HR: create/edit/publish/close job; candidate: search published-only jobs,
   apply once, observe status history and notifications.
5. Candidate: upload real PDF/DOCX, download/delete; reject invalid files;
   build/export each template; ATS checks only candidate-owned resumes.
6. HR: create/publish assessment, candidate answers once, results not exposed
   to another candidate. Schedule an interview, record check-in and feedback.
7. HR shortlists after review, recommends only eligible interviewed applicants;
   company admin approves/declines; candidate sees only final decision.
8. Candidate opens TalentX/company support tickets; verify role-limited
   reply/escalation/resolution and notification recipient isolation.

Do not mark deployment, email delivery, transaction safety, or security
boundaries as live-verified until these scenarios pass with real dependencies.

### Build blocker repaired

The MCP email server contained a leftover Git merge conflict in its interview
invitation template. That conflict was resolved without changing the email
message wording. Python syntax checks should run before attempting live email
integration.

## Scope clarification: recruitment platform only

TalentX is for hiring and recruitment, not employee administration.
Company administrators can edit their recruitment-company profile and invite
HR recruiters for hiring workflows. HR invitation endpoints remain available.
No company employee listing, employee-status editing, payroll or HRIS management
endpoints are part of Phase 5. Candidate recruitment, job listings, assessments,
interviews, hiring decisions, notifications and support are unchanged.
