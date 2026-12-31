"""Build bounded evidence and citations from the same verified excerpts."""
MAX_EVIDENCE = 5
MAX_EXCERPT_CHARS = 1200
MAX_CONTEXT_CHARS = 6000


def bounded_evidence(evidence):
    output, seen, remaining = [], set(), MAX_CONTEXT_CHARS
    for item in evidence[:MAX_EVIDENCE]:
        excerpt = item["text"][:min(MAX_EXCERPT_CHARS, remaining)]
        if not excerpt.strip():
            continue
        key = (item["document_id"], excerpt)
        if key in seen:
            continue
        seen.add(key)
        output.append({**item, "text": excerpt})
        remaining -= len(excerpt)
        if remaining <= 0:
            break
    return output
