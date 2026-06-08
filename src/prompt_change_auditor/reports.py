"""Report rendering for Markdown, JSON, JUnit XML, and SARIF."""

import json
from dataclasses import asdict
from xml.sax.saxutils import escape

from .models import SEVERITY_ORDER
from .redaction import redact_text


def finding_to_dict(finding):
    data = asdict(finding)
    data["message"] = redact_text(data.get("message"))
    data["snippet"] = redact_text(data.get("snippet"))
    return data


def result_to_dict(result):
    return {
        "target": result.target,
        "old_target": result.old_target,
        "summary": result.summary,
        "files": [
            {
                "path": prompt_file.relative_path,
                "variables": prompt_file.variables,
                "line_count": prompt_file.line_count,
                "char_count": prompt_file.char_count,
            }
            for prompt_file in result.files
        ],
        "findings": [finding_to_dict(finding) for finding in result.findings],
    }


def render_json(result):
    return json.dumps(result_to_dict(result), ensure_ascii=False, indent=2) + "\n"


def render_sarif(result):
    rules = {}
    for finding in result.findings:
        rules.setdefault(
            finding.rule_id,
            {
                "id": finding.rule_id,
                "name": finding.rule_id,
                "shortDescription": {"text": finding.rule_id},
                "fullDescription": {"text": _rule_description(finding)},
                "help": {
                    "text": "Review prompt changes, variables, output contracts, and eval fixtures before merging."
                },
                "defaultConfiguration": {"level": _sarif_level(finding.severity)},
                "properties": {
                    "severity": finding.severity,
                    "tool": "prompt-change-auditor",
                },
            },
        )
    payload = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "prompt-change-auditor",
                        "informationUri": "https://github.com/yanqr213/prompt-change-auditor",
                        "rules": list(rules.values()),
                    }
                },
                "results": [_finding_to_sarif(finding) for finding in result.findings],
                "properties": {
                    "target": result.target,
                    "old_target": result.old_target,
                    "summary": result.summary,
                },
            }
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_markdown(result):
    lines = [
        "# Prompt Change Auditor Report",
        "",
        "## Summary",
        "",
        "- Target: `%s`" % result.target,
        "- Old target: `%s`" % (result.old_target or "not provided"),
        "- Files scanned: %d" % result.summary.get("files_scanned", 0),
        "- Findings: %d" % result.summary.get("finding_count", 0),
        "- Errors: %d" % result.summary.get("errors", 0),
        "- Warnings: %d" % result.summary.get("warnings", 0),
        "- Info: %d" % result.summary.get("info", 0),
        "",
        "## Findings",
        "",
    ]
    if not result.findings:
        lines.append("No findings.")
    else:
        lines.append("| Severity | Rule | File | Line | Message |")
        lines.append("| --- | --- | --- | --- | --- |")
        for finding in sorted(result.findings, key=lambda item: (-SEVERITY_ORDER.get(item.severity, 0), item.rule_id)):
            lines.append("| %s | `%s` | `%s` | %s | %s |" % (
                finding.severity,
                finding.rule_id,
                finding.file_path or "",
                finding.line or "",
                redact_text(finding.message).replace("|", "\\|"),
            ))
            if finding.snippet:
                lines.append("")
                lines.append("> `%s`" % redact_text(finding.snippet).replace("`", "\\`"))
                lines.append("")
    lines.extend(["", "## Files", ""])
    if not result.files:
        lines.append("No supported prompt files were found.")
    else:
        lines.append("| File | Variables | Lines | Characters |")
        lines.append("| --- | --- | ---: | ---: |")
        for prompt_file in result.files:
            lines.append("| `%s` | `%s` | %d | %d |" % (
                prompt_file.relative_path,
                ", ".join(prompt_file.variables),
                prompt_file.line_count,
                prompt_file.char_count,
            ))
    return "\n".join(lines) + "\n"


def render_junit(result):
    tests = len(result.findings) or 1
    failures = len([finding for finding in result.findings if finding.severity == "error"])
    skipped = len([finding for finding in result.findings if finding.severity == "info"])
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<testsuite name="prompt-change-auditor" tests="%d" failures="%d" skipped="%d">' % (tests, failures, skipped),
    ]
    if not result.findings:
        lines.append('  <testcase classname="prompt-change-auditor" name="no-findings" />')
    for index, finding in enumerate(result.findings, 1):
        name = "%s:%s" % (finding.rule_id, finding.file_path or "project")
        lines.append('  <testcase classname="prompt-change-auditor" name="%s">' % escape(name))
        body = escape(redact_text(finding.message))
        if finding.severity == "error":
            lines.append('    <failure message="%s">%s</failure>' % (escape(finding.rule_id), body))
        elif finding.severity == "warning":
            lines.append('    <system-out>%s</system-out>' % body)
        else:
            lines.append('    <skipped message="%s" />' % escape(finding.rule_id))
        lines.append("  </testcase>")
    lines.append("</testsuite>")
    return "\n".join(lines) + "\n"


def render_report(result, report_format):
    if report_format == "json":
        return render_json(result)
    if report_format == "junit":
        return render_junit(result)
    if report_format == "sarif":
        return render_sarif(result)
    return render_markdown(result)


def _finding_to_sarif(finding):
    result = {
        "ruleId": finding.rule_id,
        "level": _sarif_level(finding.severity),
        "message": {"text": redact_text(finding.message)},
        "properties": {
            "severity": finding.severity,
            "rule_id": finding.rule_id,
            "snippet": redact_text(finding.snippet),
            "details": finding.details,
        },
    }
    if finding.file_path:
        result["locations"] = [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": finding.file_path.replace("\\", "/")},
                    "region": {"startLine": max(int(finding.line or 1), 1)},
                }
            }
        ]
    return result


def _sarif_level(severity):
    if severity == "error":
        return "error"
    if severity == "warning":
        return "warning"
    return "note"


def _rule_description(finding):
    return "Prompt audit finding with %s severity." % finding.severity
