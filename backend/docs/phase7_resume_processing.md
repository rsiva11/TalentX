# Phase 7 / Step 71 — Resume Processing

This workflow processes **candidate-owned resumes** after an authenticated candidate
explicitly calls `POST /api/v1/candidates/resumes/{resume_id}/process`.

1. ResumeService verifies an active, email-verified candidate account.
2. The orchestration function injects ResumeRepository, the existing local
   InferenceGateway, and the private ChromaVectorStore.
3. The agent loads the exact candidate-owned MongoDB resume document, requests
   structured extraction, rejects unsupported evidence, and saves the result.
4. The agent removes previous derived vectors, generates local BGE-small-en-v1.5
   embeddings for a limited skills-only passage and upserts the vector into
   ChromaDB under `tenant_id == candidate_id`.
5. A conditional MongoDB update marks the derived index as completed. Failures
   leave the MongoDB processing record pending; retry processing to reconcile.
6. Resume deletion removes the derived index before deleting its MongoDB record
   and GridFS file.

**Security:** Chroma is not a hiring database, and candidate ID is a private
namespace, not a company tenant ID. Hiring agents cannot search candidate-owned
vectors using a company ID. Do not expose direct vector store query interfaces
to HR. Explicit candidate sharing and granular access grants are prerequisites
for downstream matching. Skills-only indexing and email/phone pattern filtering
reduce exposure but **do not guarantee PII de-identification**.

**Limitations:** This is not a fully atomic, distributed transaction across
MongoDB, GridFS, and Chroma. Parallel process/delete requests require further
serialization or a durable outbox. Index recovery after process interruption and
end-to-end testing on the deployed model/storage stack are still required.
The model does not produce calibrated confidence scores.

## Development verification

```powershell
cd D:\TalentX\backend
python -m pytest tests/test_phase7_agent_structure.py tests/test_phase7_resume_processing.py tests/test_phase7_resume_workflow.py -v
```

Install the inference dependencies defined in `requirements-inference.txt` before
running the real BGE/Chroma integration. These tests use offline mocks rather than
loading a model or starting MongoDB.
