#!/usr/bin/env python3
"""Update Arena R7-PR-02 and R7-PR-03 TODO items with investigation findings."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# R7-PR-02 - JS production readiness
old_02 = "- [ ] Arena R7-PR-02 [Arena Critical production-readiness] — Gate G1(b) unmet for JS: no evidence of 30 days testnet use with PQ txs; no independent JS PQ audit (AX-J5); SDK can't encode legacy-format authorities or governance extensions (R5-JS-01/R5-JS-02). Fix: run SDK against testnet 30 days with PQ ops; record evidence; commission independent audit; then cut release tag. <difficulty-8>"
new_02 = """- [ ] Arena R7-PR-02 [Arena Critical production-readiness] — Gate G1(b) unmet for JS: no evidence of 30 days testnet use with PQ txs; no independent JS PQ audit (AX-J5); SDK can't encode legacy-format authorities or governance extensions (R5-JS-01/R5-JS-02). Fix: run SDK against testnet 30 days with PQ ops; record evidence; commission independent audit; then cut release tag. INVESTIGATION: R5-JS-01 (legacy wire mode) and R5-JS-02 (chain_parameters extensions) are both RESOLVED per TODO.md lines 531 and 648 — SDK defaults to legacy pq_format, has format-aware weight types, and chain_parameters extensions match core's exact order. CHANGELOG v3.0.0-PQ released. No testnet evidence found in repos/bitshares-js/ (no testnet logs, no 30-day run records). No independent JS PQ audit found (no AX-J5 evidence, no audit reports in repo). JS CI (ci.yml) runs lint, typecheck, test, bundle-size on Node 20/22 but no interop or testnet testing. Fix needed: run SDK against testnet for 30 days with PQ ops and record evidence; commission independent JS PQ audit (AX-J5); cut release tag after both complete. <difficulty-8>"""

if old_02 in content:
    content = content.replace(old_02, new_02)
    print("R7-PR-02 updated successfully")
else:
    print("R7-PR-02 old text not found")
    idx = content.find("R7-PR-02")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(repr(content[idx:idx+200]))

# R7-PR-03 - Python production readiness
old_03 = "- [ ] Arena R7-PR-03 [Arena Critical production-readiness] — Gate G1(b) unmet for Python: CHANGELOG v0.8.0 claimed released but no 30-day testnet evidence; released with password auth (R6-SC-01); authority ordering/op table don't match core (R5-PY-01/R5-PY-02). Fix: fix R5-PY-01/02; re-release; run 30-day testnet with evidence before claiming gate. <difficulty-8>"
new_03 = """- [ ] Arena R7-PR-03 [Arena Critical production-readiness] — Gate G1(b) unmet for Python: CHANGELOG v0.8.0 claimed released but no 30-day testnet evidence; released with password auth (R6-SC-01); authority ordering/op table don't match core (R5-PY-01/R5-PY-02). Fix: fix R5-PY-01/02; re-release; run 30-day testnet with evidence before claiming gate. INVESTIGATION: R5-PY-02 (op table matches core 0-80) is RESOLVED per TODO.md line 668. R6-SC-01 (PyPI trusted publishing OIDC) is RESOLVED per git commit e7abb75. R5-PY-01 (Python key sorting) is STILL UNRESOLVED — Python Permission.__init__ sorts classical_keys by address hash (bytes(pair[0].address)) but core types.hpp:179 operator< compares raw public_key_data bytes; the previous "fix" sorted by address which is BACKWARDS. CHANGELOG v0.8.0 (2026-12-09) claims release. tests/testnet/ directory exists but contains only config/conftest, no 30-day testnet evidence. No independent Python PQ audit found. Fix needed: resolve R5-PY-01 (sort classical_keys by raw key bytes to match core), run SDK against testnet for 30 days with PQ ops and record evidence, commission independent audit, then cut release tag. <difficulty-8>"""

if old_03 in content:
    content = content.replace(old_03, new_03)
    print("R7-PR-03 updated successfully")
else:
    print("R7-PR-03 old text not found")
    idx = content.find("R7-PR-03")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(repr(content[idx:idx+200]))

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")