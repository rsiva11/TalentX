# Phase 11 — Step 115: text input admission

The shared inference gateway rejects non-string, blank/invisible-only, over-limit,
invalid control characters, lone surrogates and directional overrides/isolates
before routing, retries, or provider execution. Tabs, newlines, carriage returns,
valid multilingual text and ordinary joining characters are preserved verbatim.
The configured inference_max_input_chars applies to both original input and the
final prompt including JSON schema instructions. This is a character budget,
not a tokenizer budget; existing provider context policies remain in force.

Failures carry fixed codes and never echo the submitted text. Existing admin
HTTP handling maps ValueError to a bad request. No external service or model is
used by this admission check. No feature flag can disable it.

Scope: text generation through InferenceGateway. This is not semantic moderation,
prompt-injection detection, document upload protection, PII redaction, retrieval,
agent/tool authorization, speech validation or centralized audit logging.
Those need their separate Phase 11 controls. Direct provider calls are internal
and must not be exposed as public inference entry points.

Run from backend:

    python -m unittest discover -s tests -p "test_phase11_input.py" -v

CI runs these tests on push. Production readiness requires passing regression
and deployment checks; this implementation alone does not certify the platform.
