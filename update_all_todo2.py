#!/usr/bin/env python3
"""Update TODO.md with investigation findings for all open items."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

updates = []

# Qwen I14 - P2P key confirmation HMAC-SHA-256 vs SHA-384
old = """- [ ] Qwen I14 [Qwen Important crypto-agility] — P2P key confirmation uses HMAC-SHA-256 and pq_key_id() uses fc::sha256; CNSA 2.0 floor is SHA-384/512; BSIP-151 separates hash families. Fix: confirmation MAC → HMAC-SHA-384; evaluate key_id against BSIP-151 (SHA-384-truncated-256); record deviation rationale for any retained SHA-256. <difficulty-6>"""
new = """- [ ] Qwen I14 [Qwen Important crypto-agility] — P2P key confirmation HMAC-SHA-384 IS already used (node.cpp:2238-2242), BUT pq_key_id() in pq_key.cpp:117 uses SHA-256 (`SHA-256(tag || data)`). CNSA 2.0 requires SHA-384 minimum per BSIP-151. Fix: change `pq_key_id()` to use SHA-384. INVESTIGATION: node.cpp:2238-2242 uses SHA-384 for HMAC confirmation (already fixed). pq_key_id() in pq_key.cpp:117 uses SHA-256. Fix: change `pq_key_id()` to use SHA-384. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Qwen I14 updated")
else:
    print("Qwen I14 old text not found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")