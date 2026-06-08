"""Command line interface for prompt-change-auditor."""

import argparse
import os
import sys

from . import __version__
from .auditor import audit
from .models import severity_at_least
from .reports import render_report


def build_parser():
    parser = argparse.ArgumentParser(
        prog="prompt-change-auditor",
        description="Offline CLI for auditing prompt change risk.",
    )
    parser.add_argument("targets", nargs="+", help="Prompt files or directories to scan.")
    parser.add_argument("--old", nargs="*", default=None, help="Old prompt files or directories for diff risk checks.")
    parser.add_argument("--rules", help="JSON rules configuration.")
    parser.add_argument("--variables", help="JSON variable contract, either a list or {'variables': [...]}.")
    parser.add_argument("--fixtures", nargs="*", default=None, help="Eval fixture files or directories.")
    parser.add_argument("--format", choices=("markdown", "json", "junit", "sarif"), default="markdown", help="Report format.")
    parser.add_argument("--output", help="Write report to this path. Parent directories are created automatically.")
    parser.add_argument("--check", choices=("warning", "error"), help="Exit non-zero when findings meet this severity.")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return parser


def write_output(path, content):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    result = audit(
        target_paths=args.targets,
        old_paths=args.old,
        rules_path=args.rules,
        variables_path=args.variables,
        fixture_paths=args.fixtures,
    )
    content = render_report(result, args.format)
    if args.output:
        write_output(args.output, content)
    else:
        sys.stdout.write(content)
    if args.check:
        for finding in result.findings:
            if severity_at_least(finding.severity, args.check):
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
