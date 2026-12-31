# Step 116 — Document upload guardrails

Candidate resume extraction and tenant GridFS document uploads use the same
structural inspection before storage. PDF/DOCX are supported for resumes;
tenant storage also accepts UTF-8 TXT. Filename, extension, MIME (where supplied),
size, archive paths, encrypted content, bounded archive expansion and XML
structure are checked. PDF active actions, attachments, repaired documents
and unsafe links are rejected; DOCX active parts and external relationships
other than ordinary web/mail hyperlinks are rejected. PDF and DOCX parsing
runs in the existing thread offload or a storage thread offload.

The configured byte limit remains in force, with a 50 MiB hard ceiling.
PDFs are limited to 75 pages and 20,000 objects; DOCX to 600 parts and 40 MiB
uncompressed. Original bytes are retained only after admission. Some legitimate
interactive forms or complex documents may need conversion to static PDF.

This is not malware scanning, content disarm/reconstruction, or process
isolation. For untrusted public deployments add ingress request-body limits,
a bounded isolated parser service, antivirus/quarantine and dependency patching.
Existing stored documents, images and audio are outside this change.
Prompt-injection and retrieval checks are separate steps.

Run from backend:
    python -m unittest discover -s tests -p "test_phase11_document_upload.py" -v
