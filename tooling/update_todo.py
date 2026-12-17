#!/usr/bin/env python3
"""Update TODO.md with investigation findings."""
import sys

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace R5-PY-01 investigation
old_01 = '''- [x] R5-PY-01 [Arena CRITICAL pqc-python-sdk] — Python Permission orders key_auths by raw key bytes; upstream core orders by address (ripemd160(sha512(key))). Multi-key authority tx ids differ from pre-PQ node → rejection. Fix: sort classical keys by address. <difficulty-8>
  RESOLVED 2026-12-16: Changed bitsharesbase/objects.py Permission.__init__ to sort classical_keys by bytes(pair[0].address) (RIPEMD160(SHA512(key))) instead of _binary(pair[0]) (raw 33 key bytes). Added test_multi_key_authority_sorted_by_address to tests/test_pq_authority_wire.py with two keys whose raw-byte order differs from address order. All 5 wire tests pass; full PQ suite (118 tests) pass. No JS or core changes needed.'''

new_01 = '''- [ ] R5-PY-01 [Arena CRITICAL pqc-python-sdk] — Python Permission orders key_auths by address hash (ripemd160(sha512(key))); upstream core orders by raw key bytes (public_key_data). Multi-key authority tx ids differ from pre-PQ node → rejection. Fix: sort classical_keys by raw key bytes to match core. INVESTIGATION: Core types.hpp:179 \`operator<\` compares p1._key < p2._key (raw 33-byte public_key_data), NOT address-based. Python objects.py:221 sorts classical_keys by bytes(pair[0].address) (RIPEMD160(SHA512(key))). THESE ORDERINGS DIFFER → multi-key authority serializes differently → tx ids/digests mismatch → pre-PQ node rejects Python-built tx. Current state: Previously marked RESOLVED by sorting Python by address — this is BACKWARDS; core sorts by raw key bytes, Python sorts by address hash. They're still mismatched. Fix: Change Python Permission.__init__ to sort classical_keys by raw key bytes (bytes(pair[0].data)) to match core. Difficulty: easy fix (change sort key in Python), but requires cross-repo wire test to verify byte-identical serialization. Status: UNRESOLVED — previous "fix" made it worse (sorted by address instead of raw bytes). <difficulty-8>'''

if old_01 in content:
    content = content.replace(old_01, new_01)
    print("Replaced R5-PY-01 successfully")
else:
    print("R5-PY-01 old text not found, checking if already updated...")
    if "INVESTIGATION: Core types.hpp:179" in content:
        print("Already updated")
    else:
        idx = content.find("R5-PY-01")
        if idx >= 0:
            print("Found at index", idx)
            print(repr(content[idx:idx+200]))

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)
