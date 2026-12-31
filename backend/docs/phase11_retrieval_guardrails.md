# Step 117 — Retrieval guardrails

The vector store validates scope IDs, query text and result limits before
embedding. It discards cross-scope, malformed, duplicate or nonfinite hits,
and rejects structurally inconsistent responses. The admin knowledge
retriever uses the fixed platform scope, rechecks ready platform records
and exact Mongo passage identity before sending evidence to the model.
No evidence means abstention without model inference. Up to five excerpts
of 1,200 characters each are supplied and used for server-built citations.

The vector store is an internal derived-index adapter, not an authorization
boundary: callers must authenticate and resolve scope on the server.
Existing platform knowledge authorization is unchanged. Candidate private
vectors are not exposed by this knowledge endpoint. Structural checks and
source verification do not prove semantic answer correctness. Prompt-injection
detection, PII controls and output validation are separate Phase 11 steps.
No new dependencies, schema migration or reindex is required.

From backend:
    python -m unittest discover -s tests -p "test_phase11_retrieval.py" -v
