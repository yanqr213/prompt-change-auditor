# Contributing

Thanks for improving `prompt-change-auditor`.

## Development setup

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

## Guidelines

- Keep runtime dependencies out of the core package unless they are clearly necessary.
- Preserve Python 3.9 compatibility.
- Add tests for every rule, parser, renderer, or CLI behavior change.
- Keep reports deterministic so CI diffs stay readable.
- Do not commit real prompts, credentials, production PII, cache directories, or generated reports.

## Release checklist

- Run `python -m pytest`.
- Run the example audit from the README.
- Update `CHANGELOG.md`.
- Confirm the README covers new flags or config keys.
