# Step 120 — MCP tool guardrails

The existing local stdio email MCP client and all fourteen registered email
tools enforce a shared capability allowlist, exact argument names, bounded
string and integer fields, identifier and lease syntax, email validation,
and interview URL/time-window checks. The client rejects unexpected results
and verifies metadata-only responses against the requested tenant and record.
The configured timeout is capped at 120 seconds across process startup,
initialization and invocation. No automatic retry is introduced.

The existing Phase 10 persisted approval, one-use lease and SMTP uncertainty
rules remain authoritative. A failed or interrupted MCP response does not
prove that SMTP submission did not occur. The worker continues to reconcile
unknown outcomes conservatively. Legacy account notifications are internal
trusted service calls, not exposed as model tools. The local server is not
an independent OS authentication boundary; access to launch it must be
restricted. MCP SDK parsing happens before server argument validation.
Distributed call quotas, explicit tool permission policy and centralized
security logging remain separate work. No new dependency or migration.

Run from backend:
    python -m unittest discover -s tests -p "test_phase11_mcp_guardrails.py" -v
