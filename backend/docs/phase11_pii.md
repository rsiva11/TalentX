# Step 122 — PII minimization

Common email addresses, phone-like strings, PAN, Aadhaar-like numbers,
JWTs, labeled credentials, labeled dates of birth and labeled addresses
are masked in derived AI input. Known authenticated account names are
masked for resume extraction. The model must not generate identity fields;
exact local name/contact evidence can be restored only in the owner-scoped
resume response/storage. Skills containing detected identifiers or redaction
markers are excluded from new private vector entries. The resume original
remains unchanged. New platform knowledge with detected PII is rejected
before embedding; existing matching passages are excluded before inference
and citations. Existing stored vectors are not erased by this change.
General generated text and decoded structured output reject detected
identifiers. Human-authorized account and recruitment email paths retain
their required recipients and one-time tokens.

Regex detection is heuristic, not comprehensive anonymization or legal
compliance. Unknown names, unlabelled addresses, obfuscations and other
identifiers may escape detection; numeric strings may be false positives.
Existing data requires a separately authorized inventory and cleanup.
Raw resume files and private metadata remain governed by existing owner
access controls; no claim of encryption-at-rest or retention enforcement.
Speech and direct provider calls are outside this change. No new dependency
or database migration is required.

Run from backend:
    python -m unittest discover -s tests -p "test_phase11_pii.py" -v
