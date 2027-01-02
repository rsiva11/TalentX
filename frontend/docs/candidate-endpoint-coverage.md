# Phase 12 candidate endpoint coverage

Scope: registered candidate self-service routes and public job discovery. All paths below are relative to /api/v1. This is a living implementation checklist, not a claim of successful end-to-end testing. Do not expose recruiter, organization, platform or supporter-only routes in the candidate portal.

| Step | Method and path | Frontend status |
| --- | --- | --- |
| 129 | POST /candidates/register | wired |
| 129 | POST /candidates/verify-email | wired |
| 129 | POST /auth/login | wired |
| 129 | POST /auth/logout | wired |
| 129 | POST /auth/refresh | pending secure session renewal |
| 129 | GET /auth/me | pending identity display |
| 129 | POST /auth/forgot-password | pending |
| 129 | POST /auth/reset-password | pending |
| 130 | GET /candidates/profile | wired |
| 130 | POST /candidates/profile | wired, basic fields |
| 130 | PATCH /candidates/profile | wired, education/experience editors pending |
| 130 | DELETE /candidates/profile | pending |
| 130 | PUT /candidates/profile/picture | pending |
| 130 | GET /candidates/profile/picture | pending |
| 130 | DELETE /candidates/profile/picture | pending |
| 131 | POST /candidates/resumes | wired |
| 131 | GET /candidates/resumes | wired |
| 131 | GET /candidates/resumes/{resume_id} | wired |
| 131 | GET /candidates/resumes/{resume_id}/download | wired |
| 131 | DELETE /candidates/resumes/{resume_id} | wired |
| 131 | POST /candidates/resumes/{resume_id}/process | wired, result display pending |
| 132 | GET /candidates/resumes/{resume_id}/ats | pending |
| 132 | POST /candidates/resume-intelligence/resumes/{resume_id}/chat | pending |
| 133 | GET /candidates/resume-builder/templates | pending |
| 133 | GET /candidates/resume-builder/templates/{template_id}/download | pending |
| 133 | POST /candidates/resume-builder/drafts | pending |
| 133 | GET /candidates/resume-builder/drafts | pending |
| 133 | GET /candidates/resume-builder/drafts/{draft_id} | pending |
| 133 | PUT /candidates/resume-builder/drafts/{draft_id} | pending |
| 133 | GET /candidates/resume-builder/drafts/{draft_id}/download | pending |
| 134 | GET /jobs | wired |
| 134 | GET /jobs/{job_id} | pending live detail (current card data only) |
| 134 | GET /job-intelligence/jobs/{job_id} | pending |
| 134 | GET /job-intelligence/skill-sample | pending |
| 134 | GET /candidates/job-intelligence/resumes/{resume_id}/recommendations | pending |
| 135 | POST /jobs/{job_id}/applications | pending |
| 135 | GET /applications/me | count only |
| 135 | GET /applications/me/{application_id} | pending |
| 136 | GET /applications/me/{application_id}/assessments | pending |
| 136 | POST /applications/me/{application_id}/assessments/{assessment_id}/submit | pending |
| 136 | GET /applications/me/{application_id}/assessments/{assessment_id}/result | pending |
| 137 | GET /interviews/me | wired |
| 137 | GET /interviews/me/{interview_id} | pending |
| 137 | POST /interviews/me/{interview_id}/check-in | wired |
| 137 | POST /candidates/mock-interviews | pending |
| 138 | GET /candidates/mock-interviews/{session_id} | pending |
| 137 | GET /candidates/mock-interviews/{session_id}/question/audio | pending |
| 137 | POST /candidates/mock-interviews/{session_id}/answer | pending |
| 137 | POST /candidates/mock-interviews/{session_id}/answer/audio | pending |
| 137 | DELETE /candidates/mock-interviews/{session_id} | pending |
| 139 | GET /candidates/career/jobs/{job_id}/resumes/{resume_id}/plan | pending |
| 140 | GET /notifications/me | wired |
| 140 | PATCH /notifications/me/read-all | wired |
| 140 | PATCH /notifications/me/{notification_id}/read | wired |
| 140 | POST /support/tickets | pending |
| 140 | GET /support/tickets/me | pending |

## Completion gate

Reconcile this inventory against registered backend OpenAPI and service authorization before declaring Phase 12 complete. For every candidate endpoint verify correct method, request/response shape, ownership, success/error states, loading state, accessibility, and actual browser-to-backend integration. Test invalid input, expired sessions, cross-account access, duplicate actions, pagination, file upload/download, and microphone permission denial. Do not fabricate features absent from the API; document gaps and implement them separately. Existing CI build success does not certify production readiness.
