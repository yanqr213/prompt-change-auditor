"""Prompt file discovery and variable extraction."""

import os
import re
from typing import Iterable, List, Set

from .models import PromptFile


SUPPORTED_EXTENSIONS = (".md", ".txt", ".prompt", ".jinja", ".jinja2", ".mustache")

JINJA_VARIABLE_RE = re.compile(r"{{\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*}}")
BRACE_VARIABLE_RE = re.compile(r"(?<!{){\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*}(?!})")
DOLLAR_VARIABLE_RE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")


def is_supported_prompt(path):
    return path.lower().endswith(SUPPORTED_EXTENSIONS)


def discover_prompt_files(paths):
    """Return supported prompt files under the provided files or directories."""
    discovered = []
    for path in paths:
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = [name for name in dirs if name not in (".git", "__pycache__", ".pytest_cache")]
                for file_name in files:
                    full_path = os.path.join(root, file_name)
                    if is_supported_prompt(full_path):
                        discovered.append(full_path)
        elif os.path.isfile(path) and is_supported_prompt(path):
            discovered.append(path)
    return sorted(os.path.abspath(path) for path in discovered)


def extract_variables(content):
    """Extract variables written as {{var}}, {var}, or $var."""
    variables = set()
    for pattern in (JINJA_VARIABLE_RE, BRACE_VARIABLE_RE, DOLLAR_VARIABLE_RE):
        variables.update(match.group(1) for match in pattern.finditer(content))
    return sorted(variables)


def read_prompt_file(path, base_dir):
    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()
    return PromptFile(
        path=os.path.abspath(path),
        relative_path=os.path.relpath(os.path.abspath(path), os.path.abspath(base_dir)),
        content=content,
        variables=extract_variables(content),
        line_count=len(content.splitlines()),
        char_count=len(content),
    )


def load_prompt_files(paths, base_dir=None):
    if base_dir is None:
        base_dir = os.path.commonpath([os.path.abspath(path) for path in paths]) if paths else os.getcwd()
    return [read_prompt_file(path, base_dir) for path in discover_prompt_files(paths)]


def read_json_file(path):
    import json

    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def normalize_variable_list(value):
    if not value:
        return set()
    if isinstance(value, dict):
        value = value.get("variables", [])
    return set(str(item) for item in value)
