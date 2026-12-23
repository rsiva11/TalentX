"""Simple reproducible factual checks; not a fairness or hiring-quality evaluation."""
SAMPLES = [
    ("Answer using one word only: What is 2 + 2?", "4"),
    ("Answer using one word only: What language does Python use for indentation?", "whitespace"),
    ("Answer using one word only: What is the opposite of junior?", "senior"),
]


def expected_match(text: str, expected: str) -> bool:
    import re
    tokens = re.findall(r"[A-Za-z0-9]+", text.casefold())
    return expected.casefold() in tokens
