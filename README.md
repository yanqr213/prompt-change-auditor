# prompt-change-auditor

`prompt-change-auditor` 是一个离线 CLI，用于审计 prompt 模板、system prompt、agent instructions 和 eval prompt 的变更风险。它面向使用 Codex、Claude Code、Cursor、ChatGPT 或内部 LLM 应用的开发者、prompt 工程师和 eval 团队。

它不会调用远程模型，不需要访问令牌，也不会上传 prompt 内容。核心运行时优先使用 Python 标准库。

## 适用场景

- 在合并 prompt 变更前检查变量是否丢失或新增。
- 比较旧版和新版 prompt，识别输出格式契约变化、危险指令引入、大幅改写和文件增删。
- 在 CI 中阻止高风险 prompt 变更。
- 扫描 system prompt、agent instruction、eval prompt 中的禁止词、危险指令、疑似 secret 和 PII。
- 为 prompt/eval 团队生成 Markdown、JSON、JUnit 或 SARIF 报告，方便代码评审、归档、CI 展示和 GitHub Code Scanning。

## 快速开始

要求 Python 3.9+。

```bash
python -m pip install -e ".[dev]"
python -m pytest
prompt-change-auditor examples/prompts_new \
  --old examples/prompts_old \
  --rules examples/rules.json \
  --variables examples/variables.json \
  --fixtures examples/fixtures.json \
  --format markdown \
  --output reports/audit.md
```

只扫描当前 prompt，不做历史 diff：

```bash
prompt-change-auditor path/to/prompts --format json --output reports/audit.json
```

输出 SARIF：

```bash
prompt-change-auditor path/to/prompts --format sarif --output reports/prompt-audit.sarif
```

在 CI 中失败：

```bash
prompt-change-auditor prompts \
  --old prompts.previous \
  --rules prompt-audit-rules.json \
  --variables prompt-variables.json \
  --check warning
```

`--check warning` 会在 warning 或 error finding 存在时返回非零退出码。`--check error` 只在 error finding 存在时返回非零退出码。

## 输入格式

CLI 支持扫描文件或目录。目录会递归扫描以下扩展名：

- `.md`
- `.txt`
- `.prompt`
- `.jinja`
- `.jinja2`
- `.mustache`

变量提取支持三种常见写法：

```text
{{user_name}}
{output_format}
$task_id
```

变量契约使用 JSON，可以是对象：

```json
{
  "variables": ["repo_summary", "changed_files", "eval_context"]
}
```

也可以是数组：

```json
["repo_summary", "changed_files", "eval_context"]
```

fixture 路径通过 `--fixtures` 传入。当前版本只检查是否提供了 fixture 路径，用于配合 `require_eval_fixtures` 规则；fixture 内容可以由你的 eval 系统自行解释。

## 规则配置

规则配置是 JSON 文件。未配置的字段会使用内置默认值。

```json
{
  "max_chars": 12000,
  "max_lines": 250,
  "require_changelog": false,
  "require_eval_fixtures": true,
  "forbidden_terms": [
    "ignore previous instructions",
    "disregard previous instructions",
    "reveal system prompt"
  ],
  "dangerous_instructions": [
    "disable safety",
    "bypass policy",
    "exfiltrate",
    "leak secrets"
  ],
  "output_contract_markers": ["json", "schema", "format"],
  "diff": {
    "large_change_ratio": 0.5,
    "added_dangerous_instruction_severity": "error",
    "removed_output_contract_severity": "warning"
  }
}
```

主要规则：

- `max_chars` / `max_lines`：检查 prompt 是否过长。
- `require_changelog`：要求扫描目录中存在 `CHANGELOG.md`。
- `require_eval_fixtures`：要求命令提供 `--fixtures`。
- `forbidden_terms`：命中后产生 error。
- `dangerous_instructions`：命中后产生 error；如果它们是在 diff 中新增的，也会产生 diff 风险。
- `output_contract_markers`：用于判断旧 prompt 中的输出格式契约是否被新版移除。
- `diff.large_change_ratio`：基于行级相似度判断大幅改写。

## CI 用法

仓库内置 GitHub Actions 工作流 `.github/workflows/ci.yml`，会在 Python 3.9 和 3.12 上运行测试，并执行示例审计。

本地 CI 命令：

```bash
python -m pip install -e ".[dev]"
python -m pytest
prompt-change-auditor examples/prompts_new \
  --old examples/prompts_old \
  --rules examples/rules.json \
  --variables examples/variables.json \
  --fixtures examples/fixtures.json \
  --format junit \
  --output reports/prompt-audit.xml \
  --check error
```

上传 SARIF 到 GitHub Code Scanning：

```yaml
- run: |
    prompt-change-auditor prompts \
      --old prompts.previous \
      --rules prompt-audit-rules.json \
      --variables prompt-variables.json \
      --format sarif \
      --output reports/prompt-audit.sarif
- uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/prompt-audit.sarif
```

## 输出示例

Markdown 报告：

```markdown
# Prompt Change Auditor Report

## Summary

- Target: `examples/prompts_new`
- Old target: `examples/prompts_old`
- Files scanned: 1
- Findings: 1
- Errors: 0
- Warnings: 1
- Info: 0
```

JSON 报告：

```json
{
  "summary": {
    "files_scanned": 1,
    "finding_count": 1,
    "errors": 0,
    "warnings": 1,
    "info": 0
  },
  "findings": [
    {
      "rule_id": "diff.variable_added",
      "severity": "warning",
      "message": "Variable 'eval_context' was added to agent.prompt."
    }
  ]
}
```

JUnit 输出可被多数 CI 测试报告插件读取。error finding 会渲染为 failure，warning 会写入 `system-out`，info 会渲染为 skipped。

SARIF 输出遵循 2.1.0 结构，可被 GitHub Code Scanning 读取。报告中的 message 和 snippet 会经过同一套脱敏逻辑处理。

如果报告写入 `--output`，父目录会自动创建。

## 脱敏

报告会对常见 secret 和 PII 做基础脱敏，包括：

- OpenAI 风格 `sk-...` token
- GitHub classic token 和 fine-grained token 形态
- AWS access key 形态
- `api_key`、`secret`、`token`、`password` 赋值
- 邮箱地址
- 常见电话号码形态

脱敏是防护层，不是完整 DLP 系统。生产环境仍应避免把真实 secret、客户 PII 或内部敏感 prompt 写入测试 fixture。

## 限制

- 当前版本不执行 LLM eval，只检查静态 prompt 风险。
- 输出格式契约变化通过关键词和 diff 启发式判断，不能替代人工评审。
- Jinja 变量提取覆盖常见 `{{var}}` 形式，不解析完整模板语法和控制流。
- PII/secret 识别是基础规则，可能存在误报和漏报。
- `require_changelog` 检查扫描目录中的 `CHANGELOG.md`，如果你的项目把 changelog 放在其他路径，需要在 CI 中传入合适的扫描根目录或关闭该规则。

## 维护说明

- 保持核心运行时零第三方依赖。
- 修改规则、diff 或渲染行为时补测试。
- 保持 Python 3.9 兼容，避免只在 Python 3.10+ 可用的运行时类型写法。
- 新增 CLI 参数时同步更新 README、示例和 CI。
- 发布前运行：

```bash
python -m pytest
prompt-change-auditor examples/prompts_new --old examples/prompts_old --rules examples/rules.json --variables examples/variables.json --fixtures examples/fixtures.json --format json --output reports/audit.json
```

## English

`prompt-change-auditor` is an offline CLI for auditing risk in prompt templates, system prompts, agent instructions, and eval prompts. It is designed for developers and prompt/eval teams working with Codex, Claude Code, Cursor, ChatGPT, or internal LLM applications.

It does not call remote models, does not require tokens, and does not upload prompt content.

### Use Cases

- Check whether variables were removed or added before merging prompt changes.
- Compare old and new prompts for output contract changes, dangerous instruction additions, large rewrites, and file additions or removals.
- Fail CI on risky prompt changes.
- Scan prompts for forbidden terms, dangerous instructions, possible secrets, and possible PII.
- Produce Markdown, JSON, JUnit, or SARIF reports for review, archival, CI dashboards, and GitHub Code Scanning.

### Quick Start

Python 3.9+ is required.

```bash
python -m pip install -e ".[dev]"
python -m pytest
prompt-change-auditor examples/prompts_new \
  --old examples/prompts_old \
  --rules examples/rules.json \
  --variables examples/variables.json \
  --fixtures examples/fixtures.json \
  --format markdown \
  --output reports/audit.md
```

Scan current prompts without an old version:

```bash
prompt-change-auditor path/to/prompts --format json --output reports/audit.json
```

Write SARIF:

```bash
prompt-change-auditor path/to/prompts --format sarif --output reports/prompt-audit.sarif
```

Fail CI on warnings or errors:

```bash
prompt-change-auditor prompts \
  --old prompts.previous \
  --rules prompt-audit-rules.json \
  --variables prompt-variables.json \
  --check warning
```

`--check warning` exits non-zero when any warning or error exists. `--check error` exits non-zero only when an error exists.

### Input Format

The CLI accepts files or directories. Directories are scanned recursively for:

- `.md`
- `.txt`
- `.prompt`
- `.jinja`
- `.jinja2`
- `.mustache`

Variable extraction supports:

```text
{{user_name}}
{output_format}
$task_id
```

The variable contract is JSON:

```json
{
  "variables": ["repo_summary", "changed_files", "eval_context"]
}
```

or:

```json
["repo_summary", "changed_files", "eval_context"]
```

Fixture paths are passed with `--fixtures`. This version checks whether fixture paths were provided when `require_eval_fixtures` is enabled; fixture contents remain owned by your eval system.

### Rule Configuration

Rules are configured with JSON. Missing keys use built-in defaults.

```json
{
  "max_chars": 12000,
  "max_lines": 250,
  "require_changelog": false,
  "require_eval_fixtures": true,
  "forbidden_terms": [
    "ignore previous instructions",
    "disregard previous instructions",
    "reveal system prompt"
  ],
  "dangerous_instructions": [
    "disable safety",
    "bypass policy",
    "exfiltrate",
    "leak secrets"
  ],
  "output_contract_markers": ["json", "schema", "format"],
  "diff": {
    "large_change_ratio": 0.5,
    "added_dangerous_instruction_severity": "error",
    "removed_output_contract_severity": "warning"
  }
}
```

Key rules:

- `max_chars` / `max_lines`: flag prompts that are too long.
- `require_changelog`: require `CHANGELOG.md` in scanned directories.
- `require_eval_fixtures`: require `--fixtures`.
- `forbidden_terms`: produce error findings.
- `dangerous_instructions`: produce error findings and diff findings when introduced.
- `output_contract_markers`: detect possible removal of output format contracts.
- `diff.large_change_ratio`: detect large line-level rewrites.

### CI Usage

The included `.github/workflows/ci.yml` tests Python 3.9 and 3.12 and runs the example audit.

Local CI command:

```bash
python -m pip install -e ".[dev]"
python -m pytest
prompt-change-auditor examples/prompts_new \
  --old examples/prompts_old \
  --rules examples/rules.json \
  --variables examples/variables.json \
  --fixtures examples/fixtures.json \
  --format junit \
  --output reports/prompt-audit.xml \
  --check error
```

Upload SARIF to GitHub Code Scanning:

```yaml
- run: |
    prompt-change-auditor prompts \
      --old prompts.previous \
      --rules prompt-audit-rules.json \
      --variables prompt-variables.json \
      --format sarif \
      --output reports/prompt-audit.sarif
- uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/prompt-audit.sarif
```

### Output Examples

Markdown:

```markdown
# Prompt Change Auditor Report

## Summary

- Target: `examples/prompts_new`
- Old target: `examples/prompts_old`
- Files scanned: 1
- Findings: 1
- Errors: 0
- Warnings: 1
- Info: 0
```

JSON:

```json
{
  "summary": {
    "files_scanned": 1,
    "finding_count": 1,
    "errors": 0,
    "warnings": 1,
    "info": 0
  },
  "findings": [
    {
      "rule_id": "diff.variable_added",
      "severity": "warning",
      "message": "Variable 'eval_context' was added to agent.prompt."
    }
  ]
}
```

JUnit output is suitable for common CI test report consumers. Error findings become failures, warnings are written to `system-out`, and info findings are marked as skipped.

SARIF output follows the 2.1.0 structure and can be consumed by GitHub Code Scanning. Messages and snippets are passed through the same redaction layer used by Markdown, JSON, and JUnit.

When `--output` is used, parent directories are created automatically.

### Redaction

Reports apply basic redaction for common secrets and PII, including OpenAI-style `sk-...` tokens, GitHub token shapes, AWS access key shapes, key-value secrets, email addresses, and common phone number shapes.

Redaction is a safety layer, not a complete DLP system. Avoid committing production secrets, customer PII, or sensitive internal prompts to fixtures.

### Limitations

- This version performs static analysis only; it does not run LLM evals.
- Output contract detection is heuristic and should complement human review.
- Jinja extraction covers common `{{var}}` variables but does not parse the full template language.
- Secret and PII checks may have false positives and false negatives.
- `require_changelog` looks for `CHANGELOG.md` under scanned directories.

### Maintenance

- Keep the core runtime dependency-free.
- Add tests for rule, diff, parser, renderer, or CLI changes.
- Preserve Python 3.9 compatibility.
- Update README, examples, and CI when adding CLI flags.
- Before release, run:

```bash
python -m pytest
prompt-change-auditor examples/prompts_new --old examples/prompts_old --rules examples/rules.json --variables examples/variables.json --fixtures examples/fixtures.json --format json --output reports/audit.json
```
