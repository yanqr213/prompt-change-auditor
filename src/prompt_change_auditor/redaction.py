"""Basic redaction for secrets and PII in findings and reports."""

import re


SECRET_PATTERNS = [
    re.compile(r"\b(sk-[A-Za-z0-9_-]{16,})\b"),
    re.compile(r"\b(ghp_[A-Za-z0-9_]{16,})\b"),
    re.compile(r"\b(github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\b(AKIA[0-9A-Z]{12,})\b"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?([^'\"\s]{8,})"),
]

PII_PATTERNS = [
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\b(?:\+?\d[\d .()-]{7,}\d)\b"),
]


def redact_text(text):
    """Redact common secrets and PII from reportable text."""
    if text is None:
        return None
    redacted = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 2:
            redacted = pattern.sub(lambda match: "%s=<REDACTED_SECRET>" % match.group(1), redacted)
        else:
            redacted = pattern.sub("<REDACTED_SECRET>", redacted)
    for pattern in PII_PATTERNS:
        redacted = pattern.sub("<REDACTED_PII>", redacted)
    return redacted


def has_secret(text):
    return any(pattern.search(text or "") for pattern in SECRET_PATTERNS)


def has_pii(text):
    return any(pattern.search(text or "") for pattern in PII_PATTERNS)
