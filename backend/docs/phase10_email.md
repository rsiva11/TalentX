# Phase 10 recruitment email operations

## Architecture
The feature is opt-in. MongoDB is the authoritative encrypted draft and delivery
ledger. Celery Beat schedules a bounded sweep every 20 seconds; Redis carries
only tenant and email ObjectIds. Workers use atomic claims and a one-use
submission lease. The LangGraph dispatch node is deterministic, not a model
tool. The stdio MCP server rechecks current records and approval memberships
before SMTP. The approval UI is not implemented; authorized clients use HTTP.

## Setup
1. Configure the existing approved SMTP account and application password or
   provider-issued SMTP credentials. Never commit credentials. Use port 587
   with verified STARTTLS; implicit TLS and OAuth-only providers require a
   separate adapter. Verify sender authorization, SPF, DKIM and DMARC.
2. Set MCP_ENABLED=true, MCP_EMAIL_ENABLED=true, SMTP_HOST, SMTP_PORT,
   SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL, SMTP_USE_TLS=true and
   EMAIL_PUBLIC_BASE_URL to the actual frontend HTTPS origin in production.
   Keep the existing data encryption key stable and protected.
3. Apply the existing database migration command; migration
   0022_recruitment_email_indexes must succeed before enabling the feature.
4. Set RECRUITMENT_EMAIL_ENABLED=true on API, worker and beat. Deploy one
   Beat instance and the existing Celery worker. The worker subscribes to
   talentx and talentx.notifications. Use a durable private Redis broker.
5. Run Phase 10 tests against a synthetic isolated MongoDB, and run an explicit
   authorized test using a controlled recipient before sending real mail.

## HTTP contract
Base: /api/v1/organizations/{tenant_id}/recruitment-emails
- POST base: HR drafts, with kind, application_id, resource_id where required.
  Offer letters also require human-authored offer_text. No arbitrary recipient.
- GET base: tenant-scoped paginated metadata history.
- GET /{email_id}: submission status and approval metadata.
- GET /{email_id}/preview: decrypt exact reviewed content for authorized staff.
- POST /{email_id}/approve: submit the returned content_hash. HR approval queues
  assessment invitations, application status messages, and interview reminders.
  Offers require HR approval then independent company administrator approval of
  the exact same draft, in addition to an approved hiring decision.
- POST /{email_id}/cancel: cancel before any delivery attempt.

Kinds: assessment_invitation (published assessment ID), application_status
(no resource ID), offer_letter (approved hiring recommendation ID),
interview_reminder (active original interview ID). The existing HR interview
invitation endpoint sends the original invitation synchronously and remains
separate to preserve its 24-hour lifecycle. The recruiter supplies an application ID,
meeting URL and optional instructions, but no scheduled time. The candidate can
check in immediately after the invitation is accepted and until the 24-hour
expiry recorded on the interview.

## Delivery state and incident response
draft -> pending_admin (offer only) -> queued -> sending -> submitting ->
accepted / failed / unknown. Known temporary failures return to queued with
bounded exponential backoff, at most four attempts. An SMTP acknowledgement
is provider acceptance, NOT proof of inbox delivery. SMTP does not provide
reliable final delivery or bounce events; provider webhooks/DSNs are not
implemented. Unknown submissions are never automatically replayed. Inspect
provider logs and reconcile manually before any further communication.
Worker crash recovery marks expired claims unknown rather than risking duplicate
sends. A stable Message-ID helps correlate provider logs but cannot guarantee
exactly-once SMTP delivery. Drafts are immutable per source event; no automated
resend or edit after creation. Define an encrypted ledger retention and key
rotation policy before production rollout.

## Deployment commands (from backend)
Run the project's existing migration script first. Then start the API, worker,
and beat using the existing Compose profiles with the correct environment
override. Host-side worker and Beat can also run independently:
```
python -m celery -A app.workers.celery_app:celery_app worker --loglevel=INFO --pool=solo
python -m celery -A app.workers.celery_app:celery_app beat --loglevel=INFO
python -m unittest discover -s tests -p "test_phase10_*.py" -v
```
Do not run multiple Beat instances. For CI, set TALENTX_TEST_MONGO_URI to an
isolated test server, never production Atlas. Tests must not send real email.
Monitor queued/sending/unknown records, worker failures and broker backlog.
The feature is not production-certified until CI, live Redis/worker recovery,
approved-provider acceptance, and operational security checks pass.

## Existing interview invitations and MCP tools
The original synchronous invitation keeps its unique pending interview record if
the MCP transport outcome is ambiguous. HR can see pending_delivery or
delivery_unknown; candidates do not see these unconfirmed invitations.
Explicit SMTP refusal removes the pending record so HR may retry. A worker
crash or an uncertain submission requires manual reconciliation with provider
logs; there is no automatic replay or automatic activation.

Typed MCP submission tools: submit_assessment_invitation,
submit_application_status, submit_approved_offer_letter,
submit_interview_reminder. They require a one-time worker lease and enforce
the expected persisted kind. Read-only recruitment_email_status and
recruitment_email_history require an authenticated human token and return
metadata only. Never put the token or submission lease into model prompts,
model tool registries, logs, or persisted LangGraph state.
