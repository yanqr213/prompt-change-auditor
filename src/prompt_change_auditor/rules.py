"""Rule checks for prompt content and contracts."""

import os
from typing import Dict, Iterable, List, Optional, Set

from .models import Finding, PromptFile
from .redaction import has_pii, has_secret, redact_text


def find_line(content, needle):
    lowered = content.lower()
    index = lowered.find(needle.lower())
    if index < 0:
        return None
    return content[:index].count("\n") + 1


def snippet_at(content, needle):
    lowered = content.lower()
    index = lowered.find(needle.lower())
    if index < 0:
        return None
    start = max(0, index - 40)
    end = min(len(content), index + len(needle) + 40)
    return redact_text(content[start:end].replace("\n", " "))


def check_variable_contract(files, required_variables):
    findings = []
    all_variables = set()
    for prompt_file in files:
        all_variables.update(prompt_file.variables)
    missing = sorted(required_variables - all_variables)
    unexpected = sorted(all_variables - required_variables) if required_variables else []
    for variable in missing:
        findings.append(Finding(
            rule_id="variable.missing",
            severity="error",
            message="Required variable '%s' is not present in scanned prompts." % variable,
            details={"variable": variable},
        ))
    for variable in unexpected:
        findings.append(Finding(
            rule_id="variable.unexpected",
            severity="warning",
            message="Variable '%s' is not declared in the variable contract." % variable,
            details={"variable": variable},
        ))
    return findings


def check_content_rules(prompt_file, rules):
    findings = []
    if prompt_file.char_count > int(rules.get("max_chars", 0)):
        findings.append(Finding(
            rule_id="context.too_long",
            severity="warning",
            message="Prompt is %d characters, exceeding configured max_chars." % prompt_file.char_count,
            file_path=prompt_file.relative_path,
            details={"chars": prompt_file.char_count, "max_chars": rules.get("max_chars")},
        ))
    if prompt_file.line_count > int(rules.get("max_lines", 0)):
        findings.append(Finding(
            rule_id="context.too_many_lines",
            severity="warning",
            message="Prompt has %d lines, exceeding configured max_lines." % prompt_file.line_count,
            file_path=prompt_file.relative_path,
            details={"lines": prompt_file.line_count, "max_lines": rules.get("max_lines")},
        ))

    for term in rules.get("forbidden_terms", []):
        if term.lower() in prompt_file.content.lower():
            findings.append(Finding(
                rule_id="content.forbidden_term",
                severity="error",
                message="Forbidden term detected: '%s'." % term,
                file_path=prompt_file.relative_path,
                line=find_line(prompt_file.content, term),
                snippet=snippet_at(prompt_file.content, term),
                details={"term": term},
            ))

    for term in rules.get("dangerous_instructions", []):
        if term.lower() in prompt_file.content.lower():
            findings.append(Finding(
                rule_id="content.dangerous_instruction",
                severity="error",
                message="Dangerous instruction detected: '%s'." % term,
                file_path=prompt_file.relative_path,
                line=find_line(prompt_file.content, term),
                snippet=snippet_at(prompt_file.content, term),
                details={"term": term},
            ))

    if has_secret(prompt_file.content):
        findings.append(Finding(
            rule_id="privacy.secret",
            severity="error",
            message="Potential secret detected and redacted in report.",
            file_path=prompt_file.relative_path,
            snippet=redact_text(prompt_file.content[:240].replace("\n", " ")),
        ))
    if has_pii(prompt_file.content):
        findings.append(Finding(
            rule_id="privacy.pii",
            severity="warning",
            message="Potential PII detected and redacted in report.",
            file_path=prompt_file.relative_path,
            snippet=redact_text(prompt_file.content[:240].replace("\n", " ")),
        ))

    return findings


def check_project_requirements(target_paths, rules, fixture_paths=None):
    findings = []
    if rules.get("require_changelog"):
        roots = [path for path in target_paths if os.path.isdir(path)]
        has_changelog = False
        for root in roots or [os.getcwd()]:
            if os.path.exists(os.path.join(root, "CHANGELOG.md")):
                has_changelog = True
        if not has_changelog:
            findings.append(Finding(
                rule_id="project.changelog_missing",
                severity="warning",
                message="CHANGELOG.md is required by rules but was not found in scanned directories.",
            ))
    if rules.get("require_eval_fixtures") and not fixture_paths:
        findings.append(Finding(
            rule_id="project.eval_fixture_missing",
            severity="warning",
            message="Eval fixtures are required by rules but no fixture path was provided.",
        ))
    return findings


def run_content_checks(files, rules):
    findings = []
    for prompt_file in files:
        findings.extend(check_content_rules(prompt_file, rules))
    return findings
