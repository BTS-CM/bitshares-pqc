---
name: workspace-format-delint
description: >
  Format and delint all three language surfaces of the BTS-PQ-1 workspace:
  Python (black, ruff, flake8, isort), JavaScript (prettier, eslint), and C++
  (clang-format, clang-tidy, cppcheck where installed). Runs each tool in
  dry-run/check mode first, reports findings grouped by severity with
  file:line citations, then applies fixes only when explicitly instructed.
  Emits machine-readable JSON with an `auditor_model` field per AGENTS.md §11.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
  - write
  - edit
---

# Skill: Workspace Format and Delint (workspace-format-delint)

Use when finishing or reviewing changes across any repo (bitshares-core,
bitshares-js, python-bitshares, or workspace root/tooling): before declaring a
feature complete, before a merge, or when you want to verify that formatted
and lint-clean code is committed.

This skill runs deterministic formatters and linters first, then does an LLM
read-through for things tools cannot catch (line-length drift introduced by
generated code, mixed idioms across repos, TODO/FIXME left in committed code,
etc.).

## Indentation style — per-repo, never changed

The indentation style of each repo was determined from `git HEAD` (pre-PQC
baseline) and **must never be changed**. Formatters are configured or used
only in ways that preserve each repo's existing style:

| Repo | Indentation | Source |
|------|-------------|--------|
| `repos/python-bitshares` | **4 spaces** | `git show HEAD:bitshares/__init__.py` — `    "bitshares",` |
| `repos/bitshares-js` | **4 spaces** | `git show HEAD:lib/serializer/src/types.js` — `    fromByteBuffer(b) {` then `        return b.readUint8();` |
| `repos/bitshares-core` | **3 spaces** | `git show HEAD:libraries/protocol/include/graphene/protocol/pq_signature.hpp` — `   { return std::tie(...)` inside `namespace` |

**Rule:** No formatter may change a file's indentation style. If black,
prettier, or clang-format would re-indent to a different depth than the
repo's established style, do not apply it — file a finding instead.
- Python: black already uses 4 spaces; matches. ✅
- JavaScript: prettier with `.prettierrc` `tabWidth: 4` uses 4 spaces; matches. ✅
- C++: clang-format is not installed; hand-check 3-space indent against
  neighbouring code. Do not add a `.clang-format` with a different indent.

## Tooling (terminal)

### Python — repos/python-bitshares (and workspace/tooling *.py)

| Tool | Role | Binary | Config |
|------|------|--------|--------|
| black | formatter | `/venv/bin/black` | not configured (default line length 88) |
| ruff | linter + formatter | `/venv/bin/ruff` | not configured |
| flake8 | linter | not installed | `setup.cfg` / `pyproject.toml` `[flake8]` |
| isort | import sorter | not installed | `setup.cfg` / `pyproject.toml` `[isort]` |

Order: `black .` → `ruff check .` → `flake8 .` → `isort --check .`

Install missing:
```
uv pip install pylint flake8 isort
# or
pip install pylint flake8 isort
```

### JavaScript — repos/bitshares-js

| Tool | Role | Binary | Config |
|------|------|--------|--------|
| prettier | formatter | `./node_modules/.bin/prettier` | `.prettierrc` (tabWidth 4, bracketSpacing false) |
| eslint | linter | `./node_modules/.bin/eslint` | `.eslintrc` (ignores `lib/serializer/src/operations.js`) |

Order: `npx prettier --write lib test` → `npx eslint lib test`

### C++ — repos/bitshares-core (and libraries/fc)

| Tool | Role | Binary | Config |
|------|------|--------|--------|
| clang-format | formatter | not installed | none (core ships no `.clang-format`) |
| clang-tidy | static analyzer | not installed | none |
| cppcheck | static analyzer | not installed | none |

Install: `apt-get install -y clang-format clang-tidy cppcheck`

Do NOT run `clang-format` with a default style against hand-formatted
BitShares core code — it will fight the project's implicit conventions
(brace placement, 3-space indent). Only use `--dry-run --Werror` after a
`.clang-format` is added and reviewed.

## When to Use

- Before declaring any feature branch complete (all repos)
- After implementing new code or modifying existing code
- As part of the per-TODO completion contract (one commit per TODO item)
- When AGENTS.md requires a clean build and passing test suite before a work
  package is complete

## What This Skill Covers

| Category | Python | JavaScript | C++ |
|----------|--------|------------|-----|
| Formatting | black | prettier | clang-format (not available) |
| Linting | ruff, flake8 | eslint | clang-tidy, cppcheck (not available) |
| Import sorting | isort | — | — |
| Generated-code sync | — | `operations.js` vs core reflector | — |

## Checklist (every item, in order)

### 1. Python (black / ruff / flake8 / isort)

- [ ] `black --check repos/python-bitshares` reports no diff (or apply with `black repos/python-bitshares`)
- [ ] `ruff check repos/python-bitshares` reports no findings (apply with `ruff check --fix` **only for safe fixes**; never apply `--fix --unsafe-fixes` which may change semantics or remove needed imports)
- [ ] `flake8 repos/python-bitshares` reports no findings (install flake8 first)
- [ ] `isort --check-only repos/python-bitshares` reports no diff (install isort first)
- [ ] `black --check` and `ruff check` on `tooling/*.py` report no diff/findings
- [ ] Indentation is 4 spaces throughout; black default matches. ✅

### 2. JavaScript (prettier / eslint)

- [ ] `npx prettier --check repos/bitshares-js/lib repos/bitshares-js/test` reports no diff
- [ ] `npx eslint repos/bitshares-js/lib repos/bitshares-js/test` reports no findings
- [ ] `lib/serializer/src/operations.js` is eslint-ignored (generated from core); verify it is in sync via `tooling/check_js_operations_sync.py`
- [ ] Indentation is 4 spaces throughout; prettier `tabWidth: 4` matches. ✅

### 3. C++ (clang-format / clang-tidy / cppcheck — not installed)

- [ ] clang-format not installed; skip until `.clang-format` added and reviewed
- [ ] clang-tidy not installed; skip
- [ ] cppcheck not installed; skip
- [ ] Hand-check brace placement, **3-space indent**, include hygiene against neighbouring code

### 4. Generated-code invariants

- [ ] `tooling/check_js_operations_sync.py` exits 0 (operations.js matches core reflector)
- [ ] No hand edits to `repos/bitshares-js/lib/serializer/src/operations.js` outside regeneration
- [ ] No inline scripts outside `tooling/` (AGENTS.md culture rule)

### 5. Committed-code hygiene

- [ ] No `TODO`/`FIXME`/`XXX` markers in committed code (defer to `FIXME.md` with sessionID + timestamp)
- [ ] No `console.error`/`console.log` debugging left in `lib/`
- [ ] No `print(`/`pprint(` debugging left in production code (tests excepted)
- [ ] No commented-out blocks left in committed code
- [ ] No `import *` / wildcard imports in Python production code
- [ ] Line length within project convention (88 for Python, prettier default for JS)

## LLM read-through (manual pass)

After tooling is clean, read each changed file top-to-bottom and check for:

1. **Mixed idioms:** `FC_ASSERT` vs raw `assert` in core; `raise` vs naked exceptions in Python; `throw` vs `Result<T,E>` in JS.
2. **Duplicate constants:** same tag/size/prefix defined in 2+ files — centralize.
3. **Binary data in strings:** `std::string` for binary in C++; non-Buffer binary handling in JS.
4. **Const correctness:** parameters and locals never mutated are `const` (C++).
5. **Comment quality:** every guard has a "what this defends against" line; no ephemeral references.

## Output

```json
{
  "skill": "workspace-format-delint",
  "auditor_model": "<exact model string — mandatory, AGENTS.md §11>",
  "round": <N>,
  "repos": ["python-bitshares", "bitshares-js", "bitshares-core", "workspace/tooling"],
  "tools_run": {
    "python": ["black", "ruff", "flake8", "isort"],
    "javascript": ["prettier", "eslint"],
    "cpp": ["clang-format", "clang-tidy", "cppcheck"]
  },
  "findings": [
    {
      "severity": "Critical|Important|Minor|Note",
      "tool": "<tool name>",
      "rule": "<rule id or description>",
      "finding": "<description>",
      "file:line": "<location>",
      "remediation": "<specific fix>",
      "auto_fixable": true|false
    }
  ],
  "checklist": [
    { "item": "<N>", "status": "PASS|FAIL|SKIP", "evidence": "<file:line or command output>" }
  ],
  "baseline_commit": "<git rev-parse HEAD before>",
  "post_commit": "<git rev-parse HEAD after>",
  "timestamp": "<ISO 8601>"
}
```

Severity:
- `Critical` = formatting/lint issue in consensus-critical code (libraries/chain, libraries/protocol, lib/ecc) that could change semantics
- `Important` = lint finding in production code (lib/, bitshares/) that is not auto-fixable or that black/prettier/eslint would change
- `Minor` = formatting-only diff in tests, tooling, or docs
- `Note` = tool not installed or config missing; document and skip

## Red Flags — STOP and verify

- Any formatter changing consensus-critical C++ code — review by hand, do not blindly apply
- `operations.js` hand-edited (must be regenerated from core's `js_operation_serializer`)
- Any inline script outside `tooling/` (AGENTS.md rule) — move to `tooling/` with descriptive name
- Any formatter or linter changing a file's indentation depth away from the repo's established style (Python 4, JavaScript 4, C++ 3) — **reject the change, do not commit it**
