"""Top-level audit orchestration."""

import os
from typing import List, Optional

from .config import load_rules
from .diffing import check_diff
from .models import AuditResult
from .parser import load_prompt_files, normalize_variable_list, read_json_file
from .rules import check_project_requirements, check_variable_contract, run_content_checks


def build_summary(files, findings):
    return {
        "files_scanned": len(files),
        "finding_count": len(findings),
        "errors": len([finding for finding in findings if finding.severity == "error"]),
        "warnings": len([finding for finding in findings if finding.severity == "warning"]),
        "info": len([finding for finding in findings if finding.severity == "info"]),
    }


def audit(target_paths, old_paths=None, rules_path=None, variables_path=None, fixture_paths=None):
    old_paths = old_paths or []
    fixture_paths = fixture_paths or []
    rules = load_rules(rules_path)
    target_base = common_base(target_paths)
    old_base = common_base(old_paths) if old_paths else target_base
    files = load_prompt_files(target_paths, base_dir=target_base)
    old_files = load_prompt_files(old_paths, base_dir=old_base) if old_paths else []

    findings = []
    required_variables = set()
    if variables_path:
        required_variables = normalize_variable_list(read_json_file(variables_path))
    findings.extend(check_variable_contract(files, required_variables))
    findings.extend(run_content_checks(files, rules))
    findings.extend(check_project_requirements(target_paths, rules, fixture_paths))
    if old_paths:
        findings.extend(check_diff(old_files, files, rules))

    return AuditResult(
        target=", ".join(target_paths),
        old_target=", ".join(old_paths) if old_paths else None,
        files=files,
        findings=findings,
        summary=build_summary(files, findings),
    )


def common_base(paths):
    if not paths:
        return os.getcwd()
    absolute = [os.path.abspath(path) for path in paths]
    if len(absolute) == 1 and os.path.isfile(absolute[0]):
        return os.path.dirname(absolute[0])
    return os.path.commonpath(absolute)
