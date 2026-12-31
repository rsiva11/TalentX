# Step 121 — Output validation and sanitization

The shared language-model gateway validates plain-text completions before
returning them. Outer whitespace is trimmed; unsafe control characters,
reserved chat tokens, invisible-only results and recognized active markup
are rejected. Original structured string values (including evidence quotes)
are preserved. JSON is parsed without repair, with duplicate-key and non-finite
number rejection, a 128 KiB raw output budget, a 32 KiB per-string budget,
maximum depth 16 and 12,000 visited values. Parsed and schema-validated
values are checked, with strict existing Pydantic schema contracts retained.
Invalid completions do not trigger gateway retry/fallback. Public errors
do not expose model output or Pydantic validation details.

This is a conservative plain-text policy, not a complete HTML sanitizer
or a guarantee of semantic correctness. Legitimate active-markup code
examples can be rejected. Render returned strings as text and apply
context-specific escaping at HTML/URL/SQL/template sinks. Never execute
generated content. PII, bias and human decision controls remain separate.
Speech transcription, direct provider calls and non-LLM outputs are outside
this change. No new dependency or migration.

Run from backend:
    python -m unittest discover -s tests -p "test_phase11_output.py" -v
