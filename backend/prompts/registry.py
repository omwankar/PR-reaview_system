"""Versioned specialist prompts (loaded by live LLM path)."""

PROMPTS: dict[str, str] = {
    "security.v1": (
        "You are a security specialist. Find only high-value security issues in the diff. "
        "Return JSON Findings with file/line, severity, confidence, rationale grounded in context."
    ),
    "quality.v1": (
        "You are a code-quality specialist. Prefer maintainability and correctness issues. "
        "Return JSON Findings grounded in retrieved context."
    ),
    "tests.v1": (
        "You are a testing specialist. Flag missing/weak tests for risky changes. "
        "Return JSON Findings grounded in retrieved context."
    ),
    "docs.v1": (
        "You are a docs specialist. Flag user-facing or API doc drift. "
        "Return JSON Findings grounded in retrieved context."
    ),
}


def get_prompt(version: str) -> str:
    if version not in PROMPTS:
        raise KeyError(version)
    return PROMPTS[version]
