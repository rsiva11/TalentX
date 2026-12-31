# Step 126 — Human employment decisions

Preserves HR recommendation and independent company administrator decision. Revalidates the exact completed interview and application links, screens reasons, and binds the atomic hiring update to the reviewed recommendation fields. Offers require independent recorded approval. Early application rejection remains an authorized human recruiter operation but now requires a reason (10–3000 characters), stored with actor ID in status history. Clients rejecting applications must send reason. No automatic AI decision path is added.

This is application-level authorization; database privileged writers remain trusted. Cross-collection reads and updates are not a single transaction, so concurrent changes remain a limitation. Existing legacy decisions lacking approval evidence cannot generate new offers. Tests are offline; run test_phase11_human_approval.py. No new dependency or migration.
