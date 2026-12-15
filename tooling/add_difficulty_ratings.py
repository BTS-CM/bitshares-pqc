#!/usr/bin/env python3
"""Add <difficulty-N> ratings to each open task in the merged review section of TODO.md.

Heuristic (defensible, consistent):
- severity baseline: CRITICAL=7, Important=5, Minor=3
- complexity up-weight: consensus/wire/fork/activation/crypto/P2P/wallet/memo/+2
- docs/cleanup/naming/whitespace down-weight: -2
- clamp to 1..10
"""
import re
import sys

path = "/workspace/TODO.md"
with open(path) as f:
    lines = f.readlines()

# Find the merged section header.
section_start = None
for i, ln in enumerate(lines):
    if ln.startswith("## Merged Review Findings (Dec 2026 reviews:"):
        section_start = i
        break
if section_start is None:
    print("merged section header not found", file=sys.stderr)
    sys.exit(1)

severity_map = {"CRITICAL": 7, "Important": 5, "Minor": 3}
up_keywords = [
    "consensus", "wire format", "fork", "activation", "crypto", "p2p", "wallet",
    "memo", "block", "transaction", "signature", "authority", "threshold",
    "serialization", "runtime", "build", "supply chain", "release", "signing",
    "canary", "state hash", "governance", "replay", "fee", "bridge",
]
down_keywords = ["docs", "documentation", "cleanup", "whitespace", "naming", "style", "readme", "minor", "housekeeping"]

def rating(text):
    sev = 5
    low = text.lower()
    for k, v in severity_map.items():
        if k.lower() in low:
            sev = v
            break
    low = text.lower()
    for kw in up_keywords:
        if kw in low:
            sev += 1
            break
    for kw in down_keywords:
        if kw in low:
            sev -= 1
            break
    return max(1, min(10, sev))

out = []
in_section = False
for idx, ln in enumerate(lines):
    if idx == section_start:
        in_section = True
    if in_section and ln.startswith("- [ ]"):
        text = ln[len("- [ ] "):]
        d = rating(text)
        ln = ln.rstrip("\n") + f" <difficulty-{d}>\n"
    out.append(ln)

with open(path, "w") as f:
    f.writelines(out)
print("done; section_start=", section_start)
