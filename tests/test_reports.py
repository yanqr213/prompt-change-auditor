import json
import xml.etree.ElementTree as ET

from prompt_change_auditor.models import AuditResult, Finding, PromptFile
from prompt_change_auditor.reports import render_json, render_junit, render_markdown


def result():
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
                message="Found token=not_a_real_secret_value",
                file_path="agent.prompt",
                snippet="token=not_a_real_secret_value",
            )
        ],
        summary={"files_scanned": 1, "finding_count": 1, "errors": 1, "warnings": 0, "info": 0},
    )


def test_render_json_redacts_secret():
    data = json.loads(render_json(result()))
    assert data["findings"][0]["snippet"] == "token=<REDACTED_SECRET>"


def test_render_markdown_contains_summary():
    markdown = render_markdown(result())
    assert "# Prompt Change Auditor Report" in markdown
    assert "privacy.secret" in markdown
    assert "not_a_real_secret_value" not in markdown


def test_render_junit_is_valid_xml():
    xml_text = render_junit(result())
    root = ET.fromstring(xml_text)
    assert root.attrib["failures"] == "1"
