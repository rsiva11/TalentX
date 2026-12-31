# Step 119 — Agent execution guardrails

The twelve-agent registry and fan-out validate bounded JSON state, reject
known credential field names, enforce the existing bound scope, and verify
response identity and successful status before publishing results. Handlers
receive a copy of the validated request. Payloads are limited to 64 KiB,
results to 256 KiB, depth to 16 and visited nodes to 12,000. Fan-out admits
at most twelve unique agents; the existing concurrency semaphore remains.
Ambiguous timeouts are no longer retried. Connection failures may retry
only for the existing side-effect-free allowlist. Candidate advisory receives
a 120-second cooperative timeout and explicit graph recursion limit.
Recruitment panel evidence and handoffs are bounded; human review stays
on the existing durable checkpoint path.

These checks are not a sandbox, do not terminate running native threads,
and cannot detect every secret embedded in arbitrary text. Per-process
concurrency is still not a distributed quota. Individual domain services
remain responsible for authorization, and direct domain paths retain their
existing controls. Tool permissions, PII redaction and final hiring approval
are separate steps. No database migration or new dependency is required.

Run from backend:
    python -m unittest discover -s tests -p "test_phase11_agent_execution.py" -v
