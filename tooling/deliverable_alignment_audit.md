# Cross-Cutting Deliverable Alignment Verification Audit

**Date:** 2026-12-11
**Auditor:** Nemotron 3.5 Super VL 120B
**Scope:** Verify FIXME.md "resolved" claims against actual code; identify new issues.
**Model:** nvidia/nemotron-3.5-super-vl-120b-a12b

## Summary

| Category | Count |
|----------|-------|
| VERIFIED_RESOLVED | 10 |
| NEW_ISSUE (code does not match FIXME claim) | 7 |
| PARTIALLY_RESOLVED (conditional) | 1 |

Seven NEW_ISSUE findings were discovered. Five of these are cross-repo wire-format mismatches that break PQ interoperability between C++ core, bitshares-js, and python-bitshares. Two are missing implementation (CI, 90% migration tracking). One FIXME item was marked resolved but the code still contains the bug.

---

## NEW_ISSUE Findings

### 1. PQ public key wire format: C++ omits length prefix; JS/Python include it

- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_key.hpp:16-26`
- **FILE:** `/workspace/repos/bitshares-js/lib/serializer/src/types.js:1026-1031`
- **FILE:** `/workspace/repos/python-bitshares/bitsharesbase/pq/variants.py:168-169`
- **Status:** NEW_ISSUE
- **Details:** C++ `fc::raw::pack` for `pq_public_key_type` writes `tag(1 byte) || data` with **no length prefix**. JS `Types.public_key_variant` (static_variant of `Types.bytes()`) writes `varint32(tag) || varint32(length) || data` (varbytes, **with length prefix**). Python `PublicKeyVariant.__bytes__` writes `varint(type) + varint(len(data)) + data` (**with length prefix**). C++ and JS/Python produce different byte streams for the same key, breaking cross-repo serialization interop (AX-J1 / AX-RJ). The tag numbering itself matches (0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=SHA-256 commitment), but the framing does not.

### 2. PQ signature wire format: C++ includes key_ref and no length prefix; JS/Python omit key_ref and add length prefix

- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_signature.hpp:51-59`
- **FILE:** `/workspace/repos/bitshares-js/lib/ecc/src/SignatureVariant.js:67-71`
- **FILE:** `/workspace/repos/python-bitshares/bitsharesbase/pq/variants.py:168-169` (SignatureVariant inherits `__bytes__`)
- **Status:** NEW_ISSUE
- **Details:** C++ `pq_signature_type` pack writes `tag(1) || key_ref(32) || sig(N)` with no length prefix. JS `SignatureVariant.appendByteBuffer` writes `varint32(tag) || varint32(length) || sig_bytes` — no key_ref, with length prefix. Python `SignatureVariant.__bytes__` writes `varint(type) + varint(len(data)) + data` — no key_ref, with length prefix. C++ `check_authority()` looks up PQ signatures by `key_ref` (`pq_signature_store::find_signature(key_ref)`). JS/Python signatures that omit key_ref cannot be matched by C++ authority verification. PQ-signed transactions from JS/Python clients will fail C++ validation.

### 3. JS signed_transaction serializer omits pq_signatures field

- **FILE:** `/workspace/repos/bitshares-js/lib/serializer/src/operations.js:1732-1739`
- **Status:** NEW_ISSUE
- **Details:** `signed_transaction` serializer declares only `signatures: array(bytes(65))` (legacy 65-byte compact secp256k1 signatures). There is **no `pq_signatures` field**. C++ `signed_transaction` has both `signatures` and `pq_signatures` (a `flat_set<pq_signature_type>`). The JS SDK cannot serialize or transmit PQ signatures in transactions, making PQ transaction interop with C++ core impossible. Same gap exists for `signed_block_header` (only `witness_signature: _(65)`, no `witness_pq_signature`).

### 4. PQ memo nonce encoded as decimal string (FIXME marked resolved, code not fixed)

- **FILE:** `/workspace/repos/bitshares-js/lib/ecc/src/pq_memo.js:154`
- **FILE:** `/workspace/repos/python-bitshares/bitsharesbase/pq/memo.py:202`
- **Status:** NEW_ISSUE (FIXME-ses-20261211-000161 and -000162 claim RESOLVED, but code unchanged)
- **Details:** JS `encodePQMemo()` returns `nonce: BigInt("0x" + nonce.toString("hex")).toString()` — a decimal ASCII string. Python `encode_memo_dict()` returns `"nonce": str(int.from_bytes(nonce, "big"))` — also a decimal ASCII string. Both FIXME items said to change to `nonce.hex()` (raw hex bytes) matching `from_ek`/`to_ek`/`ct` fields. The binary `encode_memo()`/`serialize()` paths use raw 12-byte nonce correctly, but the dict form (used for transfer operations) uses decimal strings that cannot be concatenated with other hex fields to reconstruct the canonical wire format. Cross-repo decode fails when nonce is included as decimal.

### 5. BTSKEM prefix mapped to ML-DSA-87 tag in JS (same as Python bug -000165)

- **FILE:** `/workspace/repos/bitshares-js/lib/ecc/src/PublicKeyVariant.js:53`
- **FILE:** `/workspace/repos/python-bitshares/bitsharesbase/pq/variants.py:76`
- **Status:** NEW_ISSUE (Python side: FIXME-ses-20261211-000165; JS side: never flagged)
- **Details:** JS `TYPE_BY_PREFIX[PREFIX_KEM] = KEY_TYPE_MLDSA_87` — a BTSKEM-prefixed key decoded via `fromPublicKeyString()` gets tag 0 (ML-DSA-87) but the raw data is a 1568-byte ML-KEM encapsulation key, not a 2592-byte ML-DSA-87 public key. Python has the identical mapping at `variants.py:76`. This causes size-mismatch verification failures if a BTSKEM key is ever deserialized through the public-key path instead of `from_kem_string()`.

### 6. No CI configuration exists anywhere in the workspace

- **FILE:** `/workspace/` (entire workspace)
- **Status:** NEW_ISSUE
- **Details:** `glob **/.github/workflows/*` returned zero files. No CI configuration exists in any repo. FIXME items reference `.github/workflows/npm-publish.yml` (-000075), `.github/workflows/pypi-publish.yml` (-000072), `.github/workflows/gitian.yml` (-000071), and `.github/workflows/reproducible-build.yml` (-000071) — none of these files exist. Supply-chain release gates (npm provenance, PyPI trusted publishing, reproducible builds, Gitian) cannot run without CI workflows.

### 7. No 90% migration tracking or enforcement code exists

- **FILE:** `/workspace/repos/` (entire codebase)
- **Status:** NEW_ISSUE
- **Details:** Gate G2 requires "90% of active-account value migrated to PQ authorities" before legacy sunset. `grep` for `90%`, `migration.*threshold`, `active_account.*pq`, `pq.*migration.*track` found only unrelated `biteur_market_fee * 9 / 10` (90% market fee) in `settle_tests.cpp:1769,1873`. No code tracks migration progress, no code enforces a 90% threshold, no code gates sunset on migration metrics. This is a missing consensus-critical component.

---

## VERIFIED_RESOLVED Findings

### 8. PQ authority verification: check_authority() verifies tags 0 and 3 cryptographically

- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/transaction.cpp:220-270`
- **Status:** VERIFIED_RESOLVED
- **Details:** `sign_state::check_authority()` iterates `auth.pq_key_auths.value`, looks up each signature by `key_ref` in `_pq_sigs`, and dispatches on tag: tag 0 (ML-DSA-87) → `pq_dual_verify` against `_tx_digest`; tag 3 (Hybrid) → `pq_dual_verify` on the PQ leg. Tags 1 (ML-DSA-65 reserved) and 2 (SLH-DSA agility slot) are skipped by design. Enforces `verified_pq_weight == total_pq_weight` — all PQ key_auths must have verified signatures. Tags 0 and 3 are cryptographically verified, not mere key_ref presence.

### 9. Dual verifier: primary and secondary backends differ — but only with liboqs build

- **FILE:** `/workspace/repos/bitshares-core/libraries/fc/src/crypto/pq_verifier.cpp:15-87`
- **Status:** PARTIALLY_RESOLVED (conditional)
- **Details:** With `FC_PQ_BACKEND_LIBOQS`: primary = OpenSSL `mldsa87_verify`, secondary = liboqs `OQS_SIG_verify` (truly independent implementation). `dual_verification_available()` returns true only when OpenSSL AND (liboqs or AWSLC) are compiled. Default OpenSSL-only build: `secondary_backend_verify` calls the **same** `mldsa87_verify` as primary — identical code path, not independent. Dual verification provides real crypto independence only when built with liboqs or AWSLC.

### 10. PQ block signing: state_anchor set before sign_pq(), included in digest

- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/db_block.cpp:704-712`
- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/block.cpp:85-112`
- **Status:** VERIFIED_RESOLVED
- **Details:** `state_anchor.value = compute_state_hash()` is set at line 707, immediately before `sign_pq()` at line 711. `pq_signing_digest()` clears only `witness_pq_signature` (not state_anchor), then `copy.digest()` serializes the full header including `state_anchor` (it is a reflected field at `block.hpp:71,93`). State anchor is bound into the PQ signature and cannot be tampered with post-signing per Spec M.6.

### 11. Wallet V2: Argon2id + AES-256-GCM, PQ keys persisted

- **FILE:** `/workspace/repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet_structs.hpp:180-209`
- **FILE:** `/workspace/repos/bitshares-core/libraries/wallet/wallet.cpp:1282-1310`
- **FILE:** `/workspace/repos/bitshares-core/libraries/wallet/wallet_sign.cpp:134-152`
- **Status:** VERIFIED_RESOLVED
- **Details:** `wallet_data.version = 2`, `kdf_identifier = 1` (Argon2id + AES-256-GCM). `unlock()` uses `fc::argon2id_hash(password, "", argon2_tier::light)` + `aes_256_gcm_open`. `set_password()` and `encrypt_keys()` use Argon2id + `aes_256_gcm_seal`. `pq_private_keys` map persists PQ private keys to wallet file. `local_memo_store` maps recipient+key_id to plaintext memo. SHA-512 remains only for legacy `password_checksum` and brainkey derivation — not for wallet encryption.

### 12. Confidential ops: governance-gated disable, not time-only

- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/confidential_evaluator.cpp:39,89,137`
- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/db_block.cpp:113-124`
- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:76-136`
- **Status:** VERIFIED_RESOLVED
- **Details:** `transfer_to_blind_evaluator::do_evaluate`, `transfer_from_blind_evaluator::do_evaluate`, and `blind_evaluator` all check `d.is_pq_serialization_active()` (which checks `pq_emergency_sunset` one-way latch, `pq_serialization_active` governance parameter, and `HARDFORK_BTS_PQ_1_TIME` time floor). `pq_emergency_sunset` cannot be cleared (one-way latch at committee_member_evaluator.cpp:92-99). `disabled_pq_schemes` uses cumulative OR (`current | proposed`) to prevent splitting a full disable across votes (G1). `pq_authority_deadline` cannot be extended or cleared after sunset (G2).

### 13. PQ memo: C++ / Python / JS use identical binary wire format and KDF

- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/pq_memo.cpp:71-148`
- **FILE:** `/workspace/repos/python-bitshares/bitsharesbase/pq/memo.py:69-120`
- **FILE:** `/workspace/repos/bitshares-js/lib/ecc/src/pq_memo.js:112-160`
- **Status:** VERIFIED_RESOLVED (binary format; see #4 for dict-form nonce issue)
- **Details:** All three serialize as `version(1) || sender_ek(1568) || kem_ct(1568) || nonce(12) || ct+tag(var)`. Context string: SHA-384("BTS-PQ-memo-v1" + "-hybrid"/"-pq" || sender_ek || recipient_ek || kem_ct). Key derivation: HKDF-SHA-384(ikm=shared_secret, salt="", info=context, L=32). GCM plaintext = SHA-256(message)[0:4] || message. Binary formats are byte-identical across all three implementations.

### 14. Argon2id: vendored PHC reference implementation, no longer throws

- **FILE:** `/workspace/repos/bitshares-core/libraries/fc/vendor/argon2/` (include + src directories exist)
- **FILE:** `/workspace/repos/bitshares-core/libraries/fc/src/crypto/argon2id.cpp`
- **Status:** VERIFIED_RESOLVED
- **Details:** PHC reference Argon2 implementation vendored into `fc`, compiled into the fc library. `argon2id_derive()` no longer throws `fc::exception("Argon2id not available in OpenSSL backend")`. Real `argon2id_hash_raw()` call replaces the throwing stub.

### 15. Governance invariants G1 and G2 enforced

- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:102-136`
- **Status:** VERIFIED_RESOLVED
- **Details:** G1: `disabled_pq_schemes` cumulative = `current_disabled | proposed_disabled`, rejects if all 4 PQ schemes disabled. G2: After sunset (emergency_sunset set or deadline reached), any `pq_authority_deadline` change that clears it (proposed == 0) or extends it (proposed > current) is rejected with `pq_ecdsa_reenable_prohibited`.

---

## Observations (not blocking, but noteworthy)

### 16. hybrid_leg_digest() unused in production code

- **FILE:** `/workspace/repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp:104`
- **FILE:** `/workspace/repos/bitshares-core/tests/tests/pq_authorization_tests.cpp:130-157`
- **Details:** `hybrid_leg_digest()` is defined and tested, but `check_authority()` in `transaction.cpp` uses `_tx_digest` directly for hybrid (tag 3) verification, not `hybrid_leg_digest()`. Marked "resolved by design" in FIXME-ses-20261211-000180, but the function is genuinely unused in production. Hybrid classical leg is not separately cryptographically verified — only the PQ leg is checked via `pq_dual_verify`.

### 17. G3 (protected profile) and G4 (forced migration) deferred to Fork 2

- **FILE:** `/workspace/repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp`
- **Details:** `pq_protected_profile_active` parameter declared but no enforcement code (Fork 2 scope). No forced-migration path or migration window logic exists (Fork 2 scope). These are documented as deferred in FIXME.md, not new issues.

### 18. JS tests cannot run (module resolution failure)

- **FILE:** `/workspace/repos/bitshares-js/test/serializer/operations_test.js`
- **Details:** `npx mocha` fails with `ERR_MODULE_NOT_FOUND: Cannot find module '/workspace/repos/bitshares-js/lib/serializer/src/operations'`. The ESM import path does not resolve — may need build step or different test runner configuration.

---

## Conclusion

Seven NEW_ISSUE findings require attention:

1. **PQ public key wire format mismatch** (C++ no length prefix vs JS/Python varbytes) — breaks all PQ key serialization interop
2. **PQ signature missing key_ref** in JS/Python — breaks C++ authority verification of PQ-signed transactions
3. **JS signed_transaction omits pq_signatures** — JS cannot create PQ-signed transactions at all
4. **PQ memo nonce as decimal string** — FIXME claimed resolved, code still broken (dict form only)
5. **BTSKEM→ML-DSA-87 tag mapping** in JS (and Python) — wrong tag for KEM keys
6. **No CI workflows** — release gates cannot execute
7. **No 90% migration tracking** — Gate G2 criterion unimplemented

Items 1-5 are cross-repo wire-format defects that directly break PQ consensus interoperability. They must be fixed before any mainnet PQ activation. Items 6-7 are missing implementation components for release and governance gates.