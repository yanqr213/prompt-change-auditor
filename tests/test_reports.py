import json
import xml.etree.ElementTree as ET

from prompt_change_auditor.models import AuditResult, Finding, PromptFile
from prompt_change_auditor.reports import render_json, render_junit, render_markdown, render_sarif


def result():
    secret_text = "token" + "=not_a_real_secret_value"
    return AuditResult(
        target="prompts",
        old_target=None,
        files=[
            PromptFile(
                path="agent.prompt",
                relative_path="agent.prompt",
                content="Hello {{name}}",
                variables=["name"],
                line_count=1,
                char_count=14,
            )
        ],
        findings=[
            Finding(
                rule_id="privacy.secret",
                severity="error",
                message=f"Found {secret_text}",
                file_path="agent.prompt",
                snippet=secret_text,
            )
        ],
        summary={"files_scanned": 1, "finding_count": 1, "errors": 1, "warnings": 0, "info": 0},
    )


def test_render_json_redacts_secret():
    data = json.loads(render_json(result()))
    assert data["findings"][0]["snippet"] == "token" + "=<REDACTED_SECRET>"


def test_render_markdown_contains_summary():
    markdown = render_markdown(result())
    assert "# Prompt Change Auditor Report" in markdown
    assert "privacy.secret" in markdown
    assert "not_a_real_secret_value" not in markdown


def test_render_junit_is_valid_xml():
    xml_text = render_junit(result())
    root = ET.fromstring(xml_text)
    assert root.attrib["failures"] == "1"


def test_render_sarif_is_code_scanning_report_and_redacts_secret():
    data = json.loads(render_sarif(result()))

    assert data["version"] == "2.1.0"
    run = data["runs"][0]
    assert run["tool"]["driver"]["name"] == "prompt-change-auditor"
    assert run["tool"]["driver"]["rules"][0]["id"] == "privacy.secret"
    sarif_result = run["results"][0]
    assert sarif_result["level"] == "error"
    assert sarif_result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == "agent.prompt"
    assert "not_a_real_secret_value" not in json.dumps(data)
    assert "<REDACTED_SECRET>" in json.dumps(data)
