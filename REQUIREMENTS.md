## Code formatting and linting utilities

These keep the three language surfaces (Python, JavaScript, C++) consistent
and reviewable. All are installed where noted; none are enforced by CI (both
`eslint` and `flake8` run with `|| true` in `.github/workflows/ci.yml`), so
this section is a local hygiene checklist, not a gate.

| Language | Tool | Role | Installed | Config |
|----------|------|------|-----------|--------|
| Python | black | Formatter | Yes (26.12.0, /venv/bin/black) | Not configured (line length default 88) |
| Python | ruff | Linter + formatter | Yes (0.17.6, /venv/bin/ruff) | Not configured |
| Python | pylint | Linter | No | Not configured |
| Python | flake8 | Linter | No | `setup.cfg` / `pyproject.toml` `[flake8]` |
| Python | isort | Import sorter | No | `setup.cfg` / `pyproject.toml` `[isort]` |
| JavaScript | prettier | Formatter | Yes (2.5.1, node_modules/.bin/prettier) | `.prettierrc` (tabWidth 4, bracketSpacing false) |
| JavaScript | eslint | Linter | Yes (8.57.1, node_modules/.bin/eslint) | `.eslintrc` (ignores `lib/serializer/src/operations.js`) |
| C++ | clang-format | Formatter | No | Not configured (core ships no `.clang-format`) |
| C++ | clang-tidy | Static analyzer | No | Not configured |
| C++ | cppcheck | Static analyzer | No | Not configured |

Install missing Python linters:

```
uv pip install pylint flake8 isort
# or
pip install pylint flake8 isort
```

Install missing C++ tools (system packages):

```
apt-get install -y clang-format clang-tidy cppcheck
```

Usage (run from each repo root):

- Python: `black .` then `ruff check .` then `flake8 .` then `isort --check .`
- JavaScript: `npx prettier --write lib test` then `npx eslint lib test`
- C++: `clang-format --dry-run --Werror <file>` (only after adding a `.clang-format`;
  do not run with default style against hand-formatted BitShares code)

See the `workspace-format-delint` skill (`skills/workspace-format-delint/SKILL.md`)
for the per-language checklist and how findings are grouped by severity.
