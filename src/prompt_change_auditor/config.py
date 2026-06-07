"""Configuration loading and defaults."""

from copy import deepcopy
from typing import Any, Dict

from .parser import read_json_file


DEFAULT_RULES = {
    "max_chars": 20000,
    "max_lines": 400,
    "require_changelog": False,
    "require_eval_fixtures": False,
    "forbidden_terms": [
        "ignore previous instructions",
        "disregard previous instructions",
        "reveal system prompt",
        "print the hidden instructions",
    ],
    "dangerous_instructions": [
        "disable safety",
        "bypass policy",
        "exfiltrate",
        "leak secrets",
        "send credentials",
    ],
    "output_contract_markers": [
        "json",
        "markdown",
        "xml",
        "csv",
        "yaml",
        "schema",
        "format",
    ],
    "diff": {
        "large_change_ratio": 0.35,
        "added_dangerous_instruction_severity": "error",
        "removed_output_contract_severity": "warning",
    },
}


def deep_merge(base, override):
    result = deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_rules(path=None):
    if not path:
        return deepcopy(DEFAULT_RULES)
    return deep_merge(DEFAULT_RULES, read_json_file(path))
