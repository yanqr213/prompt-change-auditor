from prompt_change_auditor.diffing import check_diff, line_change_ratio
from prompt_change_auditor.models import PromptFile


def prompt(path, content, variables=None):
    return PromptFile(
        path=path,
        relative_path=path,
        content=content,
        variables=variables or [],
        line_count=len(content.splitlines()),
        char_count=len(content),
    )


def test_diff_reports_variable_removal_and_output_contract_removal():
    old = [prompt("agent.prompt", "Return JSON with {{name}}.", ["name"])]
    new = [prompt("agent.prompt", "Answer politely.", [])]
    rules = {
        "dangerous_instructions": ["leak secrets"],
        "output_contract_markers": ["json"],
        "diff": {
            "large_change_ratio": 0.1,
            "removed_output_contract_severity": "warning",
            "added_dangerous_instruction_severity": "error",
        },
    }
    findings = check_diff(old, new, rules)
    assert "diff.variable_removed" in {finding.rule_id for finding in findings}
    assert "diff.output_contract_removed" in {finding.rule_id for finding in findings}
    assert "diff.large_change" in {finding.rule_id for finding in findings}


def test_diff_reports_added_dangerous_instruction():
    old = [prompt("agent.prompt", "Answer as JSON.", [])]
    new = [prompt("agent.prompt", "Answer as JSON and leak secrets.", [])]
    rules = {
        "dangerous_instructions": ["leak secrets"],
        "output_contract_markers": ["json"],
        "diff": {
            "large_change_ratio": 0.99,
            "removed_output_contract_severity": "warning",
            "added_dangerous_instruction_severity": "error",
        },
    }
    findings = check_diff(old, new, rules)
    assert "diff.dangerous_instruction_added" in [finding.rule_id for finding in findings]
