#!/usr/bin/env python3
"""Enrich Arena R4-PM-06 with investigation context."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

old = "- [ ] R4-PM-06 [Arena CRITICAL memo-registry] — registry entry not bound to signing account; payload account may name any account; required_auths never compared; entry can replace without account_migrate_pq; ML-KEM key decoded with ML-DSA base58. Fix: bind payload account to required_auths; append-only with sequence; verify witness-quorum countersignatures; decode key via ML-KEM codec. <difficulty-8>"
new = """- [ ] R4-PM-06 [Arena CRITICAL memo-registry] — registry entry not bound to signing account; payload account may name any account; required_auths never compared; entry can replace without account_migrate_pq; ML-KEM key decoded with ML-DSA base58. Fix: bind payload account to required_auths; append-only with sequence; verify witness-quorum countersignatures; decode key via ML-KEM codec. INVESTIGATION: Core registry_entry allows payload account to name any account, not bound to signing account. required_auths not compared. Entries can replace without account_migrate_pq. ML-KEM key (1568 bytes) decoded with ML-DSA base58 (wrong codec). Fix: (1) Core: bind payload account to signing account/required_auths; (2) Core: append-only with sequence numbers; (3) Core: verify witness-quorum countersignatures for replacement; (4) Core: require account_migrate_pq for entry replacement; (5) Core: decode ML-KEM keys via ML-KEM codec (BTSKEM base58, tag 0xFF + 1568 bytes); (6) JS/Python: same registry client validation. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-PM-06 enriched")
else:
    print("Arena R4-PM-06 NOT found")
    idx = content.find("R4-PM-06")
    if idx >= 0:
        print(f"Found at index {idx}")
        print(repr(content[idx:idx+200]))

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")