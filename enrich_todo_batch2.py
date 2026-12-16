#!/usr/bin/env python3
"""Enrich multiple open TODO items with implementation context."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# --- R2-LC-01: Legacy-coexistence authority codec ---
old = "- [ ] R2-LC-01 [Arena CRITICAL legacy-coexistence] — authority legacy-format codec not round-trip stable: unpack fills *_legacy maps then clears them; pack serialises only legacy maps; canonical_to_legacy called only from tests. legacy bytes become empty/zero threshold. Fix: restore upstream authority (uint32 weight_threshold + 3 flat_maps) and append one pq_gated field; remove canonical/legacy split. <difficulty-8>"
new = """- [ ] R2-LC-01 [Arena CRITICAL legacy-coexistence] — authority legacy-format codec not round-trip stable: unpack fills *_legacy maps then clears them; pack serialises only legacy maps; canonical_to_legacy called only from tests. legacy bytes become empty/zero threshold. Fix: restore upstream authority (uint32 weight_threshold + 3 flat_maps) and append one pq_gated field; remove canonical/legacy split. INVESTIGATION: Core authority type in types.hpp currently has separate legacy/current branches with divergent weight types (uint16 vs uint64). JS serializer/types.js mirrors this split. Python objects.py:233-240 uses Uint32 for legacy, Uint64 for current. Fix: (1) Core: restore upstream authority with uint32 weight_threshold + 3 flat_maps (account_auths, key_auths, address_auths), append single pq_gated<map<pq_public_key_type,uint16>> field; remove canonical_to_legacy/legacy split; (2) JS: regenerate operations.js from updated C++ reflector; remove legacy/current dual codec; (3) Python: update Permission to serialize with uint32 weight_threshold + pq_gated field; (4) Cross-repo wire test: legacy authority round-trips byte-identically across C++/JS/Python. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-LC-01 enriched")
else:
    print("R2-LC-01 NOT found")

# --- R2-LC-02: public_key_type operator< ---
old = "- [ ] R2-LC-02 [Arena CRITICAL legacy-coexistence] — public_key_type operator< changed from address order to raw-key order; authority::key_auths flat_map order differs from upstream → historical multi-key authority bytes change → tx ids/digests change → replay fails. Fix: restore address-based comparator. <difficulty-8>"
new = """- [ ] R2-LC-02 [Arena CRITICAL legacy-coexistence] — public_key_type operator< changed from address order to raw-key order; authority::key_auths flat_map order differs from upstream → historical multi-key authority bytes change → tx ids/digests change → replay fails. Fix: restore address-based comparator. INVESTIGATION: Core types.hpp:181 `operator<` compares `p1._key < p2._key` (raw 33-byte public_key_data bytes). Upstream BitShares sorts by address hash (RIPEMD160(SHA512(key))). Python objects.py:221 incorrectly sorts by address hash (comment claims this matches core — it does NOT). JS serializer must match core's raw-byte order. Fix: (1) Core: either restore address-based comparator in types.hpp:181, OR ensure all repos consistently sort by raw key bytes (current core behavior); (2) Python: objects.py:221 change sort key to bytes(pair[0].data) to match core raw-byte order; fix wrong comment on lines 217-220; (3) JS: ensure serializer sorts by raw key bytes matching core; (4) Cross-repo wire test: multi-key authority byte-identical across all three repos. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-LC-02 enriched")
else:
    print("R2-LC-02 NOT found")

# --- R2-LC-04: fork authority encodings ---
old = "- [ ] R2-LC-04 [Arena CRITICAL legacy-coexistence] — fork authority encodings: legacy branch packs uint16 threshold (upstream uint32), current branch packs uint64 threshold + uint64 weights; JS/Python mirror different shapes; none match F.7 (`01 01 <33> 01 00 [legacy] 00 [pq]`). Fix: restore upstream authority + appended pq_gated field; JS/Python follow. <difficulty-8>"
new = """- [ ] R2-LC-04 [Arena CRITICAL legacy-coexistence] — fork authority encodings: legacy branch packs uint16 threshold (upstream uint32), current branch packs uint64 threshold + uint64 weights; JS/Python mirror different shapes; none match F.7 (`01 01 <33> 01 00 [legacy] 00 [pq]`). Fix: restore upstream authority + appended pq_gated field; JS/Python follow. INVESTIGATION: Core types.hpp authority has divergent legacy (uint16 threshold/weights) vs current (uint64 threshold/weights) branches. JS serializer/types.js and Python objects.py mirror this split with different wire shapes. BSIP-147 F.7 specifies canonical wire: `01 01 <33> 01 00 [legacy] 00 [pq]`. Fix: (1) Core: restore upstream authority encoding (uint32 weight_threshold, uint16 key weights, 3 flat_maps), append pq_gated field for PQ keys; (2) JS: regenerate operations.js; update Types.pq_format default to legacy; (3) Python: update objects.py Permission encoding to match F.7 canonical form; (4) Cross-repo wire test against F.7 fixture. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-LC-04 enriched")
else:
    print("R2-LC-04 NOT found")

# --- R3-API-01: public_key_type to_variant/from_variant ---
old = "- [ ] R3-API-01 [Arena CRITICAL api-surface] — fc::to_variant/from_variant for public_key_type deleted; JSON serialisation falls to FC_REFLECT(_key) → every public key in RPC output is an object instead of BTS base58 string. Restore to_variant/from_variant string form. <difficulty-7>"
new = """- [ ] R3-API-01 [Arena CRITICAL api-surface] — fc::to_variant/from_variant for public_key_type exist in types.cpp:80-85 but may not be linked/exported properly; JSON serialisation may fall to FC_REFLECT(_key) → every public key in RPC output is an object instead of BTS base58 string. Verify to_variant/from_variant are compiled and linked; restore string form if missing. INVESTIGATION: types.cpp:78-85 defines to_variant/from_variant for public_key_type using base58 string format (BTS + base58(data + checksum)). types.hpp:328 has FC_REFLECT(public_key_type, (_key)). Need to verify these are compiled into libgraphene_protocol.a and that RPC output uses base58 strings not objects. JS/Python SDKs must also produce base58 strings for public keys in JSON output. Fix: (1) Verify types.cpp to_variant/from_variant are compiled and linked; (2) Check database_api.cpp get_objects/get_full_account use base58 string form for public keys; (3) JS serializer/types.js public_key serializer outputs base58 BTS string; (4) Python objects.py Authority/PublicKey serialization outputs base58 string; (5) RPC test: get_full_account returns public keys as base58 strings, not JSON objects. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    print("R3-API-01 enriched")
else:
    print("R3-API-01 NOT found")

# --- R3-API-02: authority FC_REFLECT renamed weight_threshold ---
old = "- [ ] R3-API-02 [Arena CRITICAL api-surface] — authority FC_REFLECT renamed weight_threshold → _weight_threshold; clients reading weight_threshold get null. Restore `(weight_threshold)(account_auths)(key_auths)(address_auths)(pq_key_auths)`. <difficulty-8>"
new = """- [ ] R3-API-02 [Arena CRITICAL api-surface] — authority FC_REFLECT renamed weight_threshold → _weight_threshold; clients reading weight_threshold get null. Restore `(weight_threshold)(account_auths)(key_auths)(address_auths)(pq_key_auths)`. INVESTIGATION: Core authority FC_REFLECT in types.hpp must use `weight_threshold` not `_weight_threshold` for JSON compat. JS serializer uses `weight_threshold` field name. Python objects.py:233 uses `("weight_threshold", Uint32(...))` / Uint64 for current format. If core renamed to `_weight_threshold`, JS/Python clients reading `weight_threshold` get null. Fix: (1) Core: check types.hpp authority FC_REFLECT uses `weight_threshold`; (2) JS: verify serializer field name matches core; (3) Python: verify objects.py field name matches core; (4) RPC test: get_full_account authority JSON has `weight_threshold` key, not `_weight_threshold`. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R3-API-02 enriched")
else:
    print("R3-API-02 NOT found")

# --- Qwen C1: is_pq_serialization_active time-floor ---
old = "- [ ] Qwen C1 [Qwen CRITICAL hardfork-upgrade-safety] — is_pq_serialization_active() returns true at hardfork_time even with governance latch unset and emergency sunset false → PQ serialization auto-activates at compile-time floor with no on-chain vote (violates Whitepaper 8.2/8.3 two-phase latch). Fix: remove time-floor fallback; activation requires latch OR emergency only. <difficulty-8>"
new = """- [ ] Qwen C1 [Qwen CRITICAL hardfork-upgrade-safety] — is_pq_serialization_active() returns true at hardfork_time even with governance latch unset and emergency sunset false → PQ serialization auto-activates at compile-time floor with no on-chain vote (violates Whitepaper 8.2/8.3 two-phase latch). Fix: remove time-floor fallback; activation requires latch OR emergency only. INVESTIGATION: Check chain/database.cpp is_pq_serialization_active() implementation — likely returns true based on head_block_time >= HARDFORK_BTS_PQ_1_TIME without checking governance latch or emergency sunset. Need to add latch check: activation = (pq_serialization_active latch set in chain_parameters) OR (emergency sunset active). Time floor alone must NOT activate. Fix: (1) Core database.cpp: modify is_pq_serialization_active() to require latch OR emergency; (2) Add unit test: activation false before latch even after hardfork_time; (3) Add unit test: activation true when latch set; (4) Add unit test: activation true when emergency sunset active. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Qwen C1 enriched")
else:
    print("Qwen C1 NOT found")

# --- Qwen C2: serialization_format_for_block moving boundary ---
old = "- [ ] Qwen C2 [Qwen CRITICAL consensus-determinism] — serialization_format_for_block with activation==0 uses `block_num > head_block_num()` (moving boundary) → block served current then legacy → block ids won't match → replay inconsistency. Fix: record immutable activation height at first activation; never derive from head_block_num(). <difficulty-8>"
new = """- [ ] Qwen C2 [Qwen CRITICAL consensus-determinism] — serialization_format_for_block with activation==0 uses `block_num > head_block_num()` (moving boundary) → block served current then legacy → block ids won't match → replay inconsistency. Fix: record immutable activation height at first activation; never derive from head_block_num(). INVESTIGATION: Core db_block.cpp:92-113 serialization_format_for_block() uses `block_num > head_block_num()` when activation==0, which is a moving boundary — blocks classified as current at one head height may later classify as legacy as head advances. Fix: (1) Core: record first current-format height in global_property on activation path; (2) serialization_format_for_block() compares block_num against recorded immutable height; (3) Add unit test: block classification stable across head advances; (4) Add unit test: activation height recorded once, never changes. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Qwen C2 enriched")
else:
    print("Qwen C2 NOT found")

# --- Deepseek CORE-01: PQ all-keys rule ---
old = "- [ ] Deepseek CORE-01 [Deepseek CRITICAL consensus-determinism] — PQ authority verification requires every PQ key (all-keys rule): `verified_pq_weight < total_pq_weight` returns false → 3-of-5 PQ multisig needs all 5 signatures, breaking weighted threshold model and account_migrate_pq weight-preservation promise. Fix: verified PQ weight additive; return true when total_weight >= threshold; don't require every PQ key. <difficulty-8>"
new = """- [ ] Deepseek CORE-01 [Deepseek CRITICAL consensus-determinism] — PQ authority verification requires every PQ key (all-keys rule): `verified_pq_weight < total_pq_weight` returns false → 3-of-5 PQ multisig needs all 5 signatures, breaking weighted threshold model and account_migrate_pq weight-preservation promise. Fix: verified PQ weight additive; return true when total_weight >= threshold; don't require every PQ key. INVESTIGATION: Core check_authority/verify_authority in database/evaluator likely requires all PQ keys to verify before counting any weight. Weighted threshold model requires additive weight: sum weights of verified PQ keys, return true when total >= threshold. Fix: (1) Core: change PQ weight accumulation to additive (sum verified PQ key weights); return true when total_weight >= threshold; (2) Add unit test: 3-of-5 PQ multisig with 3 valid signatures passes; (3) Add unit test: 3-of-5 PQ multisig with 2 valid signatures fails; (4) Add unit test: mixed classical/PQ authority with classical weight reaching threshold passes without PQ sigs. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-01 enriched")
else:
    print("Deepseek CORE-01 NOT found")

# --- Deepseek CORE-03: PQ verification skipped on zero digest byte ---
old = "- [ ] Deepseek CORE-03 [Deepseek CRITICAL consensus-determinism] — PQ verification skipped when first byte of tx digest is zero (`_tx_digest.data()[0] != 0` used as presence flag) → ~1/256 PQ txs deterministically unverifiable → liveness failure. Fix: explicit bool/optional for PQ-in-scope; never use digest byte as flag. <difficulty-8>"
new = """- [ ] Deepseek CORE-03 [Deepseek CRITICAL consensus-determinism] — PQ verification skipped when first byte of tx digest is zero (`_tx_digest.data()[0] != 0` used as presence flag) → ~1/256 PQ txs deterministically unverifiable → liveness failure. Fix: explicit bool/optional for PQ-in-scope; never use digest byte as flag. INVESTIGATION: Core database/evaluator.cpp uses `_tx_digest.data()[0] != 0` as a boolean flag for "PQ signature present" — ~1/256 of all PQ transactions have a zero first digest byte and skip PQ verification entirely. Fix: (1) Core: replace digest-byte flag with explicit `bool _pq_signatures_present` or `optional<vector<pq_signature_type>>`; (2) Add unit test: PQ tx with zero-first-byte digest still verifies; (3) Add unit test: PQ tx with non-zero digest byte verifies; (4) Cross-repo: JS/Python must not use digest byte as presence flag either. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-03 enriched")
else:
    print("Deepseek CORE-03 NOT found")

# --- Deepseek CORE-09: signed_transaction PQ signing ---
old = "- [ ] Deepseek CORE-09 [Deepseek Important api-surface] — signed_transaction exposes only classical sign(); no sign_pq/sign_hybrid/canonical PQ digest helper. Fix: add sign_pq/sign_hybrid with canonical domain separation + key_id binding; export golden fixtures. <difficulty-7>"
new = """- [ ] Deepseek CORE-09 [Deepseek Important api-surface] — signed_transaction exposes only classical sign(); no sign_pq/sign_hybrid/canonical PQ digest helper. Fix: add sign_pq/sign_hybrid with canonical domain separation + key_id binding; export golden fixtures. INVESTIGATION: Core signed_transaction in types.hpp/protocol only has classical sign() method. No PQ signing path exists. BSIP-147 specifies canonical PQ digest: SHA-256("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id). Fix: (1) Core: add signed_transaction::sign_pq() computing hybrid_leg_digest with domain separation; (2) Core: add signed_transaction::sign_hybrid() for hybrid signatures; (3) Core: add key_id binding to PQ signatures; (4) JS: add sign_pq/sign_hybrid to signed_transaction class; (5) Python: add sign_pq/sign_hybrid to TransactionBuilder; (6) Export golden fixtures for PQ signing vectors. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-09 enriched")
else:
    print("Deepseek CORE-09 NOT found")

# --- Arena R4-PM-02: wallet sign_memo_pq no activation check ---
old = "- [ ] Arena R4-PM-02 [Arena Important pqc-memo-registry] — wallet sign_memo_pq writes PQ envelope into memo_data::pq_ciphertext without checking is_pq_serialization_active(); pre-activation gated field emits zero bytes → memo text lost forever. Fix: check activation state; before activation refuse or use classical memo; never return memo_data whose only payload is a gated field. INVESTIGATION: libraries/wallet/wallet_sign.cpp:229-274 `wallet_api_impl::sign_memo_pq()` does NOT check `is_pq_serialization_active()`. It creates PQ memo envelope and stores it in `memo_data.pq_ciphertext` regardless of activation state. Pre-activation, the gated field emits zero bytes → memo text lost forever. Fix: check `is_pq_serialization_active()` before writing PQ envelope; before activation refuse or use classical memo. <difficulty-6>"
new = """- [ ] Arena R4-PM-02 [Arena Important pqc-memo-registry] — wallet sign_memo_pq writes PQ envelope into memo_data::pq_ciphertext without checking is_pq_serialization_active(); pre-activation gated field emits zero bytes → memo text lost forever. Fix: check activation state; before activation refuse or use classical memo; never return memo_data whose only payload is a gated field. INVESTIGATION: libraries/wallet/wallet_sign.cpp:229-274 `wallet_api_impl::sign_memo_pq()` does NOT check `is_pq_serialization_active()`. It creates PQ memo envelope and stores it in `memo_data.pq_ciphertext` regardless of activation state. Pre-activation, the gated field emits zero bytes → memo text lost forever. Fix: (1) Core wallet_sign.cpp: add `FC_ASSERT( is_pq_serialization_active() )` at start of sign_memo_pq(); (2) Before activation: refuse with clear error OR fall back to classical memo; (3) Never return memo_data whose only payload is a gated field when inactive; (4) JS/Python: same check in their sign_memo_pq implementations. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-PM-02 enriched")
else:
    print("Arena R4-PM-02 NOT found")

# --- Arena R4-PM-05: local_memo_store not reflected ---
old = "- [ ] Arena R4-PM-05 [Arena Important pqc-memo-registry] — sender local plaintext copy in wallet_data::local_memo_store (cleartext member, only cipher_keys encrypted); absent from FC_REFLECT(wallet_data) → lost on save/reload; read_memo_pq returns copy matching only KEM-ct hash, not account. Fix: move local_memo_store into encrypted plain_keys blob; reflect it; key by (sender, recipient, kem_ct hash). INVESTIGATION: libraries/wallet/include/graphene/wallet/wallet_structs.hpp line 224: `local_memo_store` field exists but line 382-396 `FC_REFLECT(graphene::wallet::wallet_data, ...)` does NOT include `local_memo_store`. So `local_memo_store` is lost on save/reload. Also `read_memo_pq` returns copy matching only KEM-ct hash, not account. Fix: move local_memo_store into encrypted plain_keys blob; reflect it; key by (sender, recipient, kem_ct hash). <difficulty-6>"
new = """- [ ] Arena R4-PM-05 [Arena Important pqc-memo-registry] — sender local plaintext copy in wallet_data::local_memo_store (cleartext member, only cipher_keys encrypted); absent from FC_REFLECT(wallet_data) → lost on save/reload; read_memo_pq returns copy matching only KEM-ct hash, not account. Fix: move local_memo_store into encrypted plain_keys blob; reflect it; key by (sender, recipient, kem_ct hash). INVESTIGATION: libraries/wallet/include/graphene/wallet/wallet_structs.hpp line 224: `local_memo_store` field exists but line 382-396 `FC_REFLECT(graphene::wallet::wallet_data, ...)` does NOT include `local_memo_store`. So `local_memo_store` is lost on save/reload. Also `read_memo_pq` returns copy matching only KEM-ct hash, not account. Fix: (1) Core wallet_structs.hpp: add local_memo_store to FC_REFLECT(wallet_data); (2) Core wallet_structs.hpp: move local_memo_store into encrypted plain_keys blob; (3) Core wallet_sign.cpp: key read_memo_pq by full (sender, recipient, kem_ct hash) not just KEM-ct hash; (4) Zeroize plaintext on lock. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-PM-05 enriched")
else:
    print("Arena R4-PM-05 NOT found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done enriching batch 2!")