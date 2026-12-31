# Step 123 — Pre-execution tool permissions

Internal callers explicitly select a capability group: account notifications,
interview invitations, outbox submissions, or human metadata reads.
No origin means deny. The stdio client signs a short-lived invocation permit
bound to the exact validated tool and arguments using a domain-separated
HMAC. The child consumes the environment permit before any tool side effect;
tool discovery remains available without a permit. No additional public
tool argument or database migration is introduced.

Metadata reads verify a signed access token, active organization membership,
applications:review permission, eligible role, current password version and
active Redis refresh session before reading email records. The existing
service repeats tenant authorization. Outbox delivery additionally checks
the approved organization and known communication kind, retaining the
atomic lease, current approver memberships and immutable content digest.

The origin is a trusted internal code-path classification, not a user role
assertion. Existing account and interview services retain their own business
authorization. OS-level isolation is still required: arbitrary code with
backend secrets can mint permits. The permit is single-use within its
child process, not a distributed replay ledger. Durable worker leases
remain authoritative. No new dependency or secret configuration.

Run: python -m unittest discover -s tests -p "test_phase11_tool_permissions.py" -v
