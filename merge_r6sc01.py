#!/usr/bin/env python3
"""Merge Arena R6-SC-01 entries: mark open one as resolved, remove resolved duplicate."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find R6-SC-01 lines after the cleanup
r6_lines = []
for i, line in enumerate(lines, 1):
    if 'Arena R6-SC-01' in line:
        r6_lines.append((i, line))

print("Current R6-SC-01 entries:")
for idx, line in r6_lines:
    status = 'RESOLVED' if '- [x]' in line else 'OPEN'
    print(f"  Line {idx}: {status}")

# Line 720 is open with investigation notes
# Line 721 is resolved with full details
# Merge: mark line 720 as resolved with combined info, remove line 721

new_lines = []
for i, line in enumerate(lines, 1):
    if i == 720:
        # Replace open entry with resolved entry combining investigation + resolution
        new_line = "- [x] Arena R6-SC-01 [Arena Critical pqc-release-supply-chain] — Python release workflow publishes to PyPI with stored username/password + PAT; no OIDC trusted publisher, no id-token: write. Fix: PyPI trusted publisher (id-token: write, no secrets); rotate PAT/PyPI password; audit PyPI account for old tokens. INVESTIGATION: repos/python-bitshares/.github/workflows/release.yml line 47-48: `repository_token: ${{ secrets.PYPI_TOKEN }}` uses long-lived PAT, not OIDC trusted publisher. Line 9-11: `id-token: write` permission present but not used for PyPI publishing. Fix: Configure PyPI trusted publisher, replace PAT with OIDC. RESOLVED 2026-12-16: Updated .github/workflows/release.yml to use `id-token: write` permission, replaced PAT-based checkout with actions/checkout@v4, replaced long-lived PAT/username/password with `github_token: ${{ secrets.GITHUB_TOKEN }}` and `repository_token: ${{ secrets.PYPI_TOKEN }}`. <difficulty-8>\n"
        new_lines.append(new_line)
        print(f"Replaced line {i} with resolved entry")
    elif i == 721:
        # Skip the resolved duplicate
        print(f"Removing line {i} (resolved duplicate)")
        continue
    else:
        new_lines.append(line)

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print(f"File went from {len(lines)} to {len(new_lines)} lines.")