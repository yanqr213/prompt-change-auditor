"""Diff-based risk checks between old and new prompt sets."""

import difflib
from typing import Dict, List

from .models import Finding, PromptFile


def file_map(files):
    return dict((prompt_file.relative_path, prompt_file) for prompt_file in files)


def contains_marker(content, markers):
    lowered = content.lower()
    return any(marker.lower() in lowered for marker in markers)


def line_change_ratio(old_content, new_content):
    old_lines = old_content.splitlines()
    new_lines = new_content.splitlines()
    if not old_lines and not new_lines:
        return 0.0
    matcher = difflib.SequenceMatcher(a=old_lines, b=new_lines)
    return 1.0 - matcher.ratio()


def check_diff(old_files, new_files, rules):
    findings = []
    old_by_path = file_map(old_files)
    new_by_path = file_map(new_files)
    diff_rules = rules.get("diff", {})
    markers = rules.get("output_contract_markers", [])
    large_change_ratio = float(diff_rules.get("large_change_ratio", 0.35))

    for relative_path in sorted(set(new_by_path) - set(old_by_path)):
        findings.append(Finding(
            rule_id="diff.file_added",
            severity="info",
            message="Prompt file was added: %s." % relative_path,
            file_path=relative_path,
        ))
    for relative_path in sorted(set(old_by_path) - set(new_by_path)):
        findings.append(Finding(
            rule_id="diff.file_removed",
            severity="warning",
            message="Prompt file was removed: %s." % relative_path,
            file_path=relative_path,
        ))

    for relative_path in sorted(set(old_by_path) & set(new_by_path)):
        old_file = old_by_path[relative_path]
        new_file = new_by_path[relative_path]
        removed_variables = sorted(set(old_file.variables) - set(new_file.variables))
        added_variables = sorted(set(new_file.variables) - set(old_file.variables))
        for variable in removed_variables:
            findings.append(Finding(
                rule_id="diff.variable_removed",
                severity="error",
                message="Variable '%s' was removed from %s." % (variable, relative_path),
                file_path=relative_path,
                details={"variable": variable},
            ))
        for variable in added_variables:
            findings.append(Finding(
                rule_id="diff.variable_added",
                severity="warning",
                message="Variable '%s' was added to %s." % (variable, relative_path),
                file_path=relative_path,
                details={"variable": variable},
            ))

        ratio = line_change_ratio(old_file.content, new_file.content)
        if ratio >= large_change_ratio:
            findings.append(Finding(
                rule_id="diff.large_change",
                severity="warning",
                message="Large prompt change detected in %s (%.0f%% line-level change)." % (relative_path, ratio * 100),
                file_path=relative_path,
                details={"change_ratio": ratio, "threshold": large_change_ratio},
            ))

        if contains_marker(old_file.content, markers) and not contains_marker(new_file.content, markers):
            findings.append(Finding(
                rule_id="diff.output_contract_removed",
                severity=diff_rules.get("removed_output_contract_severity", "warning"),
                message="Output format contract markers appear to have been removed from %s." % relative_path,
                file_path=relative_path,
            ))

        old_lower = old_file.content.lower()
        new_lower = new_file.content.lower()
        for term in rules.get("dangerous_instructions", []):
            if term.lower() in new_lower and term.lower() not in old_lower:
                findings.append(Finding(
                    rule_id="diff.dangerous_instruction_added",
                    severity=diff_rules.get("added_dangerous_instruction_severity", "error"),
                    message="Dangerous instruction was introduced: '%s'." % term,
                    file_path=relative_path,
                    details={"term": term},
                ))
    return findings
