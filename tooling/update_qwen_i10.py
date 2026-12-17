#!/usr/bin/env python3
"""Update Qwen I10 TODO item with investigation findings."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

old = "- [ ] Qwen I10 [Qwen Important pqc-interop-matrix] — cross-repo interop CI not evidenced; confirmed drift: SLH-DSA pset bytes (C11) and Python op tag table (C7). Fix: run x/interop-matrix across HEADs (brainkey, memo round-trip, variant serialization incl tags 78/79/80 + SLH-DSA); record byte-equality; drift fails ship gate. <difficulty-7>"

new = """- [ ] Qwen I10 [Qwen Important pqc-interop-matrix] — cross-repo interop CI not evidenced; confirmed drift: SLH-DSA pset bytes (C11) and Python op tag table (C7). Fix: run x/interop-matrix across HEADs (brainkey, memo round-trip, variant serialization incl tags 78/79/80 + SLH-DSA); record byte-equality; drift fails ship gate. INVESTIGATION: Workspace root `.github/workflows/interop-matrix.yml` exists but every backend job is placeholder `echo` commands — no actual test execution, no fixture comparison, no drift detection. Per-repo interop tests exist but run in isolation: JS `test/serializer/pq_wire_interop_test.js` compares serializer output vs core-generated `build/fixtures/pq_wire_interop.json` (AX-J1); Python `tests/test_pq_authority_wire.py` compares Permission wire hex against expected constants; `tooling/cross_repo_memo_interop.py` tests C++/Python/JS memo interop but requires manual execution. No CI job runs all three implementations together against shared fixtures. No byte-equality verification across core C++ + bitshares-js + python-bitshares for brainkey derivation, memo round-trip, or serialization of tags 78/79/80 + SLH-DSA. Confirmed drift already resolved: SLH-DSA pset bytes aligned to canonical FIPS 205 (0x00=128s, 0x01=256s); Python op tag table rebuilt to match core 0-80. Fix: replace placeholder commands in interop-matrix.yml with actual test execution (npm run test:serializer for JS noble job, pytest for Python pyca job, build_pq_wire_interop.sh for C++ jobs), add cross-repo memo interop, add aggregate step that fails on any mismatch, make workflow a required status check. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Qwen I10 updated successfully")
else:
    print("Qwen I10 old text not found")
    # Debug: show what's at that location
    idx = content.find("Qwen I10")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(repr(content[idx:idx+300]))