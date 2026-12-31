# Step 127 — Security events

Fixed JSON event names, UTC timestamp and server-generated request correlation
(where available) are emitted to the talentx.security Python logger at WARNING.
No raw prompts, exception messages, candidate identities, credentials, tool
arguments or retrieved evidence are included. Client request IDs are no longer
trusted or echoed. Events cover input/output/agent rejection, MCP admission and
permit violations, retrieval exclusions, fairness and approval checks, HTTP
authorization and rate limiting. Existing MongoDB business audit events remain.

These are operational logs, not a new durable audit collection. Configure
protected stderr/log collection for API, workers and MCP subprocesses in
deployment; child logging capture depends on transport configuration. Events
can overlap and are not unique incident counts. This does not sanitize all
third-party logs or guarantee tamper resistance, alerting or retention.
No new dependency or database migration.

Run: python -m unittest discover -s tests -p "test_phase11_security_logging.py" -v
