"""Bounded deterministic whitespace-aware chunking for admin knowledge."""
def chunks(text: str, *, size: int = 1000, overlap: int = 100) -> list[str]:
    if not 300 <= size <= 2000 or not 0 <= overlap < size:
        raise ValueError("Invalid chunk settings")
    text = " ".join(text.split())
    if not text or len(text) > 6000:
        raise ValueError("Invalid knowledge content")
    result = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)
            if space > start:
                end = space
        result.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return result
