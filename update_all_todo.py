#!/usr/bin/env python3
"""Update TODO.md with investigation findings for all open items."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

updates_made = []

def replace_item(key_phrase, new_text):
    """Replace a TODO item starting with key_phrase."""
    global content
    # Find the line containing key_phrase
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if key_phrase in line:
            # Find the end of this multi-line item
            j = i
            while j < len(lines) and not lines[j].strip().startswith('- [') and j < len(lines) - 1:
                j += 1
            # Replace lines i to j-1
            lines[i:j] = [new_text]
            content = '\n'.join(lines)
            print(f"Updated: {key_phrase[:50]}...")
            return True
    print(f"NOT FOUND: {key_phrase[:50]}...")
    return False

# R2-CB-02
replace_item("R2-CB-02 [Arena CRITICAL cross-branch-merge]", """- [ ] R2-CB-02 [Arena CRITICAL cross-branch-merge] — custom_evaluator::do_apply creates registry_object (impl-space type 2.19.x) for custom_operation id 65000 with no hardfork gate; pre-fork node rejects unknown object type. Fix: gate registry branch on is_pq_serialization_active() or make registry API-only with no chainbase object. INVESTIGATION: libraries/chain/include/graphene/chain/custom_evaluator.hpp line 41: do_evaluate() returns void_result() with NO hardfork check. Line 48: do_apply() checks `o.id == graphene::protocol::CUSTOM_OP_TYPE_REGISTRY` (65000) but has NO `FC_ASSERT( is_pq_serialization_active() )` guard. Pre-fork node receiving tag 65000 would reject it as unknown operation. The evaluator creates registry_object (impl-space type 2.19.x) which pre-fork nodes cannot parse. Fix options: (a) Add `FC_ASSERT( is_pq_serialization_active() )` at start of do_evaluate; (b) Make registry API-only with no chainbase object (skip do_apply entirely); (c) Gate the registry branch inside do_apply. Difficulty: moderate — need to understand how custom operations are dispatched in proposal creation path as well.""")

# R2-HF-08
replace_item("R2-HF-08 [Arena CRITICAL hardfork-upgrade-safety]", """- [ ] R2-HF-08 [Arena CRITICAL hardfork-upgrade-safety] — only block branch of application_impl::get_item wrapped in scoped_pq_format; transaction branch and database API methods (get_block, get_transaction, get_full_account, get_objects) pack under default format, dropping pq_signatures and changing ids. Fix: wrap every packing site under format scope for its height. INVESTIGATION: libraries/chain/db_block.cpp:92-113 `serialization_format_for_block()` already uses scoped_pq_format in fetch_block_by_id() (line 78-80) and fetch_block_by_number() (line 88-90). database_api_impl::get_block() (db_block.cpp:281-284) calls _db.fetch_block_by_number() which uses scoped_pq_format. database_api_impl::get_transaction() (line 300-306) calls _db.fetch_block_by_number() which uses scoped_pq_format. HOWEVER, database_api_impl::get_objects() (database_api.cpp:141-160) calls obj->to_variant() via FC_REFLECT WITHOUT wrapping in scoped_pq_format — PQ-gated fields in authorities would be dropped when serializing in legacy format. Fix: wrap packing in scoped_pq_format for all database API methods that serialize objects potentially containing PQ-gated fields (authorities with pq_key_auths, signed_transaction with pq_signatures). ALSO: serialization_format_for_block() line 104-105 has a moving-boundary bug: when activation==0, it uses `block_num > head_block_num()` which is a moving boundary — blocks served as current may later classify as legacy, causing fetch/unpack from wrong offset. Fix: record first current-format height in chain state (global_property) on every activation path; selector uses only recorded height.""")

# R5-PY-01
replace_item("R5-PY-01 [Arena CRITICAL pqc-python-sdk]", """- [ ] R5-PY-01 [Arena CRITICAL pqc-python-sdk] — Python Permission orders key_auths by address hash (ripemd160(sha512(key))); upstream core orders by raw key bytes (public_key_data). Multi-key authority tx ids differ from pre-PQ node → rejection. Fix: sort classical_keys by raw key bytes to match core. INVESTIGATION: Core types.hpp:179 `operator<` compares `p1._key < p2._key` (raw 33-byte public_key_data), NOT address-based. Python objects.py:221 sorts classical_keys by `bytes(pair[0].address)` (RIPEMD160(SHA512(key))). THESE ORDERINGS DIFFER → multi-key authority serializes differently → tx ids/digests mismatch → pre-PQ node rejects Python-built tx. Current state: Previously marked RESOLVED by sorting Python by address — this is BACKWARDS; core sorts by raw key bytes, Python sorts by address hash. They're still mismatched. Fix: Change Python Permission.__init__ to sort classical_keys by raw key bytes (bytes(pair[0].data)) to match core. Difficulty: easy fix (change sort key in Python), but requires cross-repo wire test to verify byte-identical serialization. Status: UNRESOLVED — previous "fix" made it worse (sorted by address instead of raw bytes). <difficulty-8>""")

# R4-PM-02
replace_item("R4-PM-02 [Arena Important pqc-memo-registry]", """- [ ] Arena R4-PM-02 [Arena Important pqc-memo-registry] — wallet sign_memo_pq writes PQ envelope into memo_data::pq_ciphertext without checking is_pq_serialization_active(); pre-activation gated field emits zero bytes → memo text lost forever. Fix: check activation state; before activation refuse or use classical memo; never return memo_data whose only payload is a gated field. INVESTIGATION: libraries/wallet/wallet_sign.cpp:229-274 `wallet_api_impl::sign_memo_pq()` does NOT check `is_pq_serialization_active()`. It creates PQ memo envelope and stores it in `memo_data.pq_ciphertext` regardless of activation state. Pre-activation, the gated field emits zero bytes → memo text lost forever. Fix: check `is_pq_serialization_active()` before writing PQ envelope; before activation refuse or use classical memo. <difficulty-6>""")

# R4-PM-05
replace_item("R4-PM-05 [Arena Important pqc-memo-registry]", """- [ ] Arena R4-PM-05 [Arena Important pqc-memo-registry] — sender local plaintext copy in wallet_data::local_memo_store (cleartext member, only cipher_keys encrypted); absent from FC_REFLECT(wallet_data) → lost on save/reload; read_memo_pq returns copy matching only KEM-ct hash, not account. Fix: move local_memo_store into encrypted plain_keys blob; reflect it; key by (sender, recipient, kem_ct hash). INVESTIGATION: libraries/wallet/include/graphene/wallet/wallet_structs.hpp line 224: `local_memo_store` field exists but line 382-396 `FC_REFLECT(graphene::wallet::wallet_data, ...)` does NOT include `local_memo_store`. So `local_memo_store` is lost on save/reload. Also `read_memo_pq` returns copy matching only KEM-ct hash, not account. Fix: move local_memo_store into encrypted plain_keys blob; reflect it; key by (sender, recipient, kem_ct hash). <difficulty-6>""")

# R6-SC-01
replace_item("Arena R6-SC-01 [Arena Critical pqc-release-supply-chain]", """- [ ] Arena R6-SC-01 [Arena Critical pqc-release-supply-chain] — Python release workflow publishes to PyPI with stored username/password + PAT; no OIDC trusted publisher, no id-token: write. Fix: PyPI trusted publisher (id-token: write, no secrets); rotate PAT/PyPI password; audit PyPI account for old tokens. INVESTIGATION: repos/python-bitshares/.github/workflows/release.yml line 47-48: `repository_token: ${{ secrets.PYPI_TOKEN }}` uses long-lived PAT, not OIDC trusted publisher. Line 9-11: `id-token: write` permission is present but not used for PyPI publishing. Fix: Configure PyPI trusted publisher in PyPI project settings, use `repository_token: ${{ secrets.PYPI_TOKEN }}` should be replaced with OIDC-based publishing via `pypa/gh-action-pypi-publish` action which natively supports OIDC. <difficulty-8>""")

# Qwen I14
replace_item("Qwen I14 [Qwen Important crypto-agility]", """- [ ] Qwen I14 [Qwen Important crypto-agility] — P2P key confirmation uses HMAC-SHA-256 and pq_key_id() uses fc::sha256; CNSA 2.0 floor is SHA-384/512; BSIP-151 separates hash families. Fix: confirmation MAC → HMAC-SHA-384; evaluate key_id against BSIP-151 (SHA-384-truncated-256); record deviation rationale for any retained SHA-256. INVESTIGATION: node.cpp:2238-2242 uses SHA-384 for HMAC confirmation (already fixed). BUT pq_key_id() in pq_key.cpp:117 uses SHA-256 (`SHA-256(tag || data)`). CNSA 2.0 requires SHA-384 minimum per BSIP-151. Fix: change `pq_key_id()` to use SHA-384. <difficulty-6>""")

# Arena R6-SC-01
replace_item("Arena R6-SC-01 [Arena Critical pqc-release-supply-chain]", """- [ ] Arena R6-SC-01 [Arena Critical pqc-release-supply-chain] — Python release workflow publishes to PyPI with stored username/password + PAT; no OIDC trusted publisher, no id-token: write. Fix: PyPI trusted publisher (id-token: write, no secrets); rotate PAT/PyPI password; audit PyPI account for old tokens. INVESTIGATION: repos/python-bitshares/.github/workflows/release.yml line 47-48: `repository_token: ${{ secrets.PYPI_TOKEN }}` uses long-lived PAT, not OIDC trusted publisher. Line 9-11: `id-token: write` permission present but not used for PyPI publishing. Fix: Configure PyPI trusted publisher, replace PAT with OIDC. <difficulty-8>""")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done!")