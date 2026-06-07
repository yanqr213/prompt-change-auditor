"""Shared data models for prompt audits."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


SEVERITY_ORDER = {"info": 0, "warning": 1, "error": 2}


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    file_path: Optional[str] = None
    line: Optional[int] = None
    snippet: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptFile:
    path: str
    relative_path: str
    content: str
    variables: List[str]
    line_count: int
    char_count: int


@dataclass
class AuditResult:
    target: str
    old_target: Optional[str]
    files: List[PromptFile]
    findings: List[Finding]
    summary: Dict[str, Any]


def severity_at_least(actual, threshold):
    """Return True when severity is at least threshold."""
    return SEVERITY_ORDER.get(actual, 0) >= SEVERITY_ORDER.get(threshold, 0)
