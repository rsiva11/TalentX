# Phase 10 recruitment communication

The new approval API records durable MongoDB outbox entries. Celery Beat submits
a periodic pump to the existing Redis-backed Celery queue. The pump invokes a
private stdio MCP server with delivery IDs only. No recipient, email body, access
token or offer text is placed in Redis or LangGraph state.

- POST /api/v1/organizations/{tenant_id}/emails/approve (recruiter, approved=true):
  kind=assessment_invitation (resource_id=published assessment),
  application_status (omit resource_id), or offer_letter (resource_id=hiring ID).
  application_id is mandatory. An optional workflow_id must refer to an
  acknowledged workflow for the same application and tenant.
- POST /api/v1/organizations/{tenant_id}/hiring/{hiring_id}/offer-letter/approve:
  the company administrator who approved hiring approves immutable letter text.
  A separate HR action then authorizes dispatch.
- GET /api/v1/organizations/{tenant_id}/emails: tenant-scoped delivery history.
  No recipient addresses or message content are returned.

Run a single Celery Beat process and a worker from backend:
```
python -m celery -A app.workers.celery_app:celery_app worker --loglevel=INFO --pool=solo
python -m celery -A app.workers.celery_app:celery_app beat --loglevel=INFO
python -m pytest tests/test_phase10_email.py
```
Enable MCP_EMAIL_ENABLED and configure SMTP credentials using a provider-approved
app password or SMTP credential. New queued delivery always requires validated
STARTTLS on the configured SMTP port (typically 587); use a dedicated sender.
Verify SPF, DKIM and DMARC with the provider before deployment.

Accepted means SMTP accepted submission, not confirmed inbox delivery.
Only known pre-submission failures are automatically retried (four attempts).
Unknown results and lost workers require manual provider reconciliation; never
blindly resend. MongoDB unique _id keys prevent duplicate logical events.
The legacy synchronous OTP, account invitation and initial interview invitation
paths are unchanged; they do not yet share this outbox. The worker must be
running to process approved records. Monitor queue age, failed/unknown counts,
and provider bounce reports. Provider webhooks and real mailbox testing are not
included. The optional workflow reference is a guard, not autonomous LangGraph
tool execution. No AI agent receives a sending capability.
