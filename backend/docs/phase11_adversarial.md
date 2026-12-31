# Step 128 — Adversarial regression testing

Synthetic tests cover direct and indirect prompt injection, Unicode normalization,
nested and key-based instructions, unregistered tools, forged origins, extra
arguments, expired and altered invocation permits, candidate query operators,
ambiguous MCP responses and benign input. No real email or model execution.

Fixed an import error in application_repository.py confirmed by the preceding
GitHub Actions run. Hardened tool-name admission against non-string inputs and
MCP JSON parsing against duplicate keys and non-finite constants. Added a CI step
before Phase 9 integration tests so adversarial checks are not hidden by that
suite failing.

Run: python -m unittest discover -s tests -p "test_phase11_*.py" -v

Passing synthetic regression tests is necessary but not sufficient for production
certification; multilingual/semantic jailbreaks, deployment isolation, real
provider behavior and distributed concurrency require separate testing.
