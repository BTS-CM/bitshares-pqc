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

## Web search (self-heal)

The native `websearch` tool returns HTTP 402 (blocked at the backend / no quota).
The `self-heal-websearch` skill (`skills/self-heal-websearch/SKILL.md`) restores it
by running the open-websearch MCP server locally via `npx` and querying it
through `webfetch` (POST endpoints via a Python `urllib` helper).

| Tool | Role | Installed | Config |
|------|------|-----------|--------|
| open-websearch | Web search MCP server daemon | No (install via `npx -y open-websearch@latest`) | Runs on `http://127.0.0.1:3000` |
| websearch.py | POST helper for `/search` | No (create at `tooling/websearch.py`) | Queries `http://127.0.0.1:3000/search` |

Procedure (from `skills/self-heal-websearch/SKILL.md`):

1. **Ask the user to restart their VPN** — outbound network access to search engines requires an active VPN.
2. Verify the daemon: `curl -s http://127.0.0.1:3000/health` → `{"status":"ok"}`
3. Install: `npx -y open-websearch@latest --help` (confirm "open-websearch CLI" prints)
4. Start daemon: `nohup npx -y open-websearch@latest serve --host 127.0.0.1 --port 3000 > /tmp/opencode/owsserver.log 2>&1 &`
5. Create `tooling/websearch.py` (Python `urllib` POST helper to `/search`) and `tooling/websearch.sh` (shell wrapper).
6. Default engine is Bing; set `DEFAULT_SEARCH_ENGINE=duckduckgo` if Bing is blocked.

**First step — ask the user to restart the VPN** before running the heal procedure. Do not proceed with search-dependent work until the VPN is confirmed working via `/health`.
