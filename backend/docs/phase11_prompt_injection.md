# Step 118 — Prompt-injection defenses

Untrusted raw admin prompts, resume text, job-generation fields, job descriptions,
knowledge questions and knowledge ingestion are inspected before interpolation,
truncation or inference. Detection uses a normalized inspection copy; original
valid evidence is not rewritten. The shared inference gateway additionally
rejects reserved chat control tokens in the assembled prompt. Retrieved
suspicious passages are excluded before model context and citations. Existing
JSON data framing and human approval boundaries remain unchanged.

These are conservative English-language heuristics, not a proof of injection
safety. False positives are possible (including security training documents);
obfuscated, multilingual and semantic attacks can evade detection. Do not
grant models unrestricted tools or secrets. Later agent/tool/output controls
remain mandatory. Existing stored knowledge is screened at retrieval; no
migration or reindex is needed. No external service or new dependency is used.

Run: python -m unittest discover -s tests -p "test_phase11_prompt_injection.py" -v
