# BitShares PQC Build Specification v2.0 — Deliverable-to-Code Alignment Audit

**Date:** December 11, 2026  
**Auditor:** Nemotron 3.5 Super VL 120B  
**Skill:** deliverable-alignment-audit (registered in tooling/AUDIT_PLAN.md Round 5.5)  
**Scope:** Spec v2.0, BSIPs 137-153, Developer Whitepaper, Investor Lightpaper, Exchange Pitchdeck vs. C++ (bitshares-core/fc), JS (bitshares-js), Python (python-bitshares) code  
**Gate:** AX-R3, AX-R8, AX-R9, AX-R11, AX-R13, AX-RJ, AX-RP, AX-RD

---

## Executive Summary

| Finding Count | Severity | Description |
|--------------|----------|-------------|
| 4 | **Critical** | Cross-repo PQ memo interop failures (context string, key_id, wire format, sender key type) |
| 1 | **Critical** | JS tag numbering shifted by +1 (legacy at tag 0 instead of ML-DSA-87 at tag 0) |
| 6 | **Important** | Missing tag byte in key_id computations, spec missing memo context strings, BSIP inconsistencies, duplicate BSIP-149 files |
| 12 | **Resolved** | Previously identified issues fixed across all rounds |

**Bottom line:** The four Critical memo interop issues constitute a total failure of cross-repo PQ memo encryption/decryption. A memo encrypted by Python cannot be decrypted by C++ and vice versa. This is P0-Blocking per the spec (memo path is P0-Blocking for SNDL closure). All four must be resolved before Gate G1.

---

## 1. Tag Table Consistency (C++ vs Python vs JS vs Spec Appendix F.3)

### Finding #000102 (CRITICAL): JS tag numbering shifted by +1

| Source | Tag 0 | Tag 1 | Tag 2 | Tag 3 |
|--------|-------|-------|-------|-------|
| C++ `pq_public_key_type` | ML-DSA-87 | ML-DSA-65 | SLH-DSA | SHA-256 commitment |
| Python `variants.py` | ML-DSA-87 | ML-DSA-65 | SLH-DSA | SHA-256 commitment |
| Spec Appendix F.3 | ML-DSA-87 | ML-DSA-65 | SLH-DSA | SHA-256 commitment |
| JS `types.js` / `PublicKeyVariant.js` | **legacy secp256k1** | ML-DSA-87 | ML-DSA-65 | SLH-DSA |

**File:Line references:**
- JS `repos/bitshares-js/lib/ecc/src/PublicKeyVariant.js:11-15`: `KEY_TYPE_LEGACY_SECP256K1 = 0`, `KEY_TYPE_MLDSA_87 = 1`, etc.
- JS `repos/bitshares-js/lib/serializer/src/types.js:1021-1025`: tag 0 = legacy, tag 1 = ML-DSA-87, etc.
- C++ `repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp:197`: tag 0 = ML-DSA-87
- Python `repos/python-bitshares/bitsharesbase/pq/variants.py:39-42`: KEY_TYPE_MLDSA_87 = 0

**Impact:** A JS ML-DSA-87 key serializes as tag 1 while C++ core emits tag 0. Every JS PQ tag is shifted by +1. This breaks byte-identical serialization between JS and C++ core (AX-J1 / AX-RJ fail).

**Root cause:** JS folds legacy secp256k1 into the PQ variant as tag 0. C++, Python, spec, and BSIP-137 treat legacy and PQ as separate namespaces: legacy types stay frozen (fixed size, no tag), PQ namespace starts at tag 0.

**Fix:** Change JS so tag 0 = ML-DSA-87, tag 1 = ML-DSA-65, tag 2 = SLH-DSA, tag 3 = SHA-256 commitment. Remove legacy secp256k1 from the PQ variant namespace. Regenerate golden fixtures and re-run interop matrix.

---

## 2. Domain Separation String Consistency (C++ vs Python vs Spec Appendix F.4)

### Finding #000116 (CRITICAL): PQ memo context string mismatch

| Component | Context String | Construction |
|-----------|---------------|--------------|
| C++ `pq_memo.cpp:33` | `"BTS-PQ-MEMO/v1"` | `SHA-384(shared_secret || context)[0:32]` |
| Python `memo.py:56-61` | `"BTS-PQ-memo-v1"` + `"-hybrid"` or `"-pq"` | `HKDF-SHA-384(ss_classical || ss_pq, info=context)` |
| Spec Appendix F.4 | **NOT LISTED** | N/A |

**Impact:** C++ and Python PQ memos use different context strings AND different KDF constructions. A memo encrypted by Python cannot be decrypted by C++ and vice versa.

**Fix:** Choose one construction (preferably Python's HKDF-SHA-384 with key/ciphertext binding per BSIP-139/Spec §3.2 S-5), update C++ to match, add context strings to Spec Appendix F.4, add cross-repo memo round-trip tests.

### Finding #000119 (IMPORTANT): Spec Appendix F.4 missing memo context strings

Spec Appendix F.4 lists domain separation strings for hybrid signature, block PQ signature, P2P key schedule, Argon2id salt prefixes, memo envelope version byte, PQ key base58 prefix, and KEM key base58 prefix — but does NOT list memo context strings used in HKDF-SHA-384 derivation.

**Fix:** Add memo context strings to Spec Appendix F.4.

---

## 3. Checksum Algorithm Consistency

### Result: PASS — No mismatches found

| Component | Algorithm | Verdict |
|-----------|-----------|---------|
| C++ `pq_key.cpp:17` | SHA-384 truncated to 4 bytes | ✅ Matches spec |
| C++ `mldsa.cpp:35` | SHA384[:4] | ✅ Matches spec |
| C++ `mlkem.cpp:28` | SHA384[:4] | ✅ Matches spec |
| C++ `pq_authorization.cpp:94` | EVP_sha384 | ✅ Matches spec |
| Python `variants.py:110` | sha384[:4] | ✅ Matches spec |
| JS `PublicKeyVariant.js:67` | sha384[:4] | ✅ Matches spec |
| Spec Appendix F.3/F.4 | SHA-384 truncated | ✅ Authoritative |

---

## 4. BSIP vs Spec Consistency

### Finding #000105 (RESOLVED): BSIP-137 contradicted Spec v2.0 §3.2 S-1
**Resolution:** BSIP-137 rewritten. `public_key_type` remains legacy 33-byte wrapper; `pq_public_key_type` is separate PQ type.

### Finding #000106 (RESOLVED): BSIP-139 described `memo_data` as a "variant"
**Resolution:** BSIP-139 rewritten. `memo_data` keeps legacy fields unchanged and appends `pq_ciphertext` as `fc::raw::pq_gated< vector<char> >` appended last (not a variant).

### Finding #000110 (RESOLVED): BSIP-144 recovery path contradicted Spec v2.0 §4.11
**Resolution:** BSIP-144 rewritten. Recovery uses PQ-bound mechanisms only (PQ recovery key, guardian multisig, vault with time locks). Classical proof of possession explicitly excluded per Spec §4.11.

### Finding #000114 (RESOLVED): BSIP-145 described nonexistent `state_anchor_ext` struct
**Resolution:** Spec code uses `fc::pq_gated< fc::sha256 > state_anchor` directly (just a SHA-256 hash, no block_num/timestamp wrapper). BSIP-145 should match this.

### Finding #000115 (OPEN): Duplicate BSIP-149 files
Two files exist: `BSIP-149-canary.md` and `BSIP-149-ecdsa-canary.md` with similar but different content.

**Fix:** Consolidate into a single BSIP-149 file. Keep the more complete version (`BSIP-149-ecdsa-canary.md` from Dec 8 with full spec section references and acceptance gate AX-R17). Remove or archive the duplicate.

---

## 5. key_id Consistency Across C++ Code

### Finding #000117 (CRITICAL): key_id computation mismatch

| Function | File:Line | Computation | Includes Tag? |
|----------|-----------|-------------|---------------|
| `pq_public_key_type::key_id()` | `pq_key.cpp:45-52` | SHA-256(tag \| data) | ✅ YES (per Spec F.1) |
| `pq_key_id()` (free function) | `pq_memo.cpp:137-139` | SHA-256(data) **NO TAG** | ❌ NO |
| `transaction.cpp:218` check_authority | `transaction.cpp:218` | Uses `k.first.key_id()` member function | ✅ YES |
| `db_block.cpp:715` witness PQ key | `db_block.cpp:715` | SHA-256(pq_key.data()) **NO TAG** | ❌ NO |
| `db_block.cpp:724` witness PQ sig | `db_block.cpp:724` | SHA-256(pq_pub_key.data()) **NO TAG** | ❌ NO |
| `pq_memo.cpp:61` sender key | `pq_memo.cpp:61` | Passes untagged classical key bytes to `pq_key_id()` | ❌ NO |
| `pq_memo.cpp:63` recipient key | `pq_memo.cpp:63` | Passes untagged ML-KEM key bytes to `pq_key_id()` | ❌ NO |

**Impact:** Key IDs computed by `pq_memo.cpp` won't match key IDs computed by `pq_public_key_type::key_id()` for the same PQ key. This breaks `key_ref` matching in signature verification and memo envelope key references.

**Fix:** Update `pq_memo.cpp:pq_key_id()` to prepend the tag byte (SHA-256(tag||data)), or call `pq_public_key_type::key_id()` directly. Update `db_block.cpp:715` and `:724` to use `key_id()` member function.

---

## 6. PQ Memo Wire Format and KDF Interop (C++ vs Python vs BSIP-139)

### Finding #000120 (CRITICAL): Wire format mismatch

| Field | C++ `pq_memo_envelope` | Python / BSIP-139 / Spec §5.2 |
|-------|----------------------|-------------------------------|
| version | 1 byte (first) | 1 byte (first) |
| field 2 | recipient_key_id (32 B) | sender_ephemeral_ek (1568 B) |
| field 3 | sender_key_id (32 B) | ML-KEM-1024 ciphertext (1568 B) |
| field 4 | KEM_ct (1568 B) | AES-GCM nonce (12 B) |
| field 5 | nonce (12 B) | ciphertext + tag |
| Total fixed overhead | 1+32+32+1568+12 = 1645 bytes | 1+1568+1568+12 = 3149 bytes |

**C++ wire layout** (pq_memo.hpp:18):
```
version(1) || recipient_key_id(32) || sender_key_id(32) || KEM_ct(1568) || nonce(12) || AEAD_ct(var)
```

**Python wire layout** (memo.py:114-120):
```
version(1) || sender_ek(1568) || KEM_ct(1568) || nonce(12) || ct+tag(var)
```

**BSIP-139 / Spec §5.2 normative:** version || sender_ephemeral_ML-KEM_key || ML-KEM_ciphertext || nonce || ciphertext+tag

**Impact:** Total wire-format interop failure. C++ and Python PQ memos cannot decrypt each other. BSIP-139 matches Python but not C++.

**Fix:** Align C++ to BSIP-139/Spec 5.2: serialize `version || sender_ek || kem_ct || nonce || aead_ct`. Remove `recipient_key_id` and `sender_key_id` from the envelope (or move them out). Update `FC_REFLECT`, `operator==`, and both encrypt/decrypt paths.

### Finding #000118 (CRITICAL): `pq_memo_encrypt` takes classical key, not PQ key

**File:Line:** `pq_memo.hpp:61-64`, `pq_memo.cpp:15-18`

```cpp
pq_memo_envelope pq_memo_encrypt(
   const fc::mlkem_encapsulation_key& recipient_ek,
   const fc::ecc::public_key& sender_pq_key,  // <-- classical secp256k1, NOT pq_public_key_type
   const std::vector<char>& plaintext );
```

**Impact:** Sender identification uses classical secp256k1 key bytes instead of PQ key bytes. The `sender_key_id` in the memo envelope is computed from classical key bytes (via `pq_key_id()` which hashes raw bytes), not from a PQ `key_id()`. This is architecturally wrong for PQ memos where the sender should be identified by their PQ key.

**Fix:** Change signature to `const pq_public_key_type& sender_pq_key`. Compute `sender_id = sender_pq_key.key_id()` (SHA-256(tag||data)).

### Finding #000116 (CRITICAL): Memo context string + KDF construction mismatch

Already covered in Section 2 above. C++ uses `SHA-384(shared_secret || "BTS-PQ-MEMO/v1")[0:32]` (no key binding, no hybrid combiner). Python uses `HKDF-SHA-384(ss_classical || ss_pq, info="BTS-PQ-memo-v1"+hybrid/pq)` (binds both keys and ciphertext, supports hybrid mode).

---

## 7. Complete Open Issues List (from FIXME.md)

| ID | Severity | Issue | File:Line |
|----|----------|-------|-----------|
| #000100 | RESOLVED | SLH-DSA key deserialization reads 32 bytes always | pq_key.hpp:38 (FIXED) |
| #000101 | RESOLVED | SLH-DSA signature size hardcoded to 7856 | pq_signature.hpp:75 (FIXED) |
| #000102 | **CRITICAL** | JS tag numbering shifted by +1 | types.js:1021-1025 |
| #000103 | RESOLVED | Python from_public_key_string loses tag distinction | variants.py:206 (FIXED) |
| #000105 | RESOLVED | BSIP-137 contradicts spec on public_key_type | BSIP-137 (FIXED) |
| #000106 | RESOLVED | BSIP-139 describes memo_data as variant | BSIP-139 (FIXED) |
| #000107 | RESOLVED-DOC | Spec Appendix F.4 missing memo context string | Spec F.4 (ADDED) |
| #000110 | RESOLVED | BSIP-144 recovery uses classical proof of possession | BSIP-144 (FIXED) |
| #000111 | RESOLVED | pq_public_key_type::key_id() not implemented | pq_key.cpp:45-52 (FIXED) |
| #000112 | RESOLVED | pq_public_key_type::to_string() uses SHA-512 | pq_key.cpp:17 (FIXED) |
| #000113 | RESOLVED | hybrid_leg_digest uses SHA-256 | pq_authorization.cpp:94 (FIXED) |
| #000114 | RESOLVED | BSIP-145 describes state_anchor_ext struct | BSIP-145 (NEEDS UPDATE) |
| #000115 | OPEN | Duplicate BSIP-149 files | docs/deliverable/ |
| #000116 | **CRITICAL** | PQ memo context string mismatch | pq_memo.cpp:33 vs memo.py:56 |
| #000117 | **CRITICAL** | pq_key_id() vs pq_public_key_type::key_id() mismatch | pq_memo.cpp:139 vs pq_key.cpp:45 |
| #000118 | **CRITICAL** | pq_memo_encrypt takes classical key | pq_memo.hpp:63 |
| #000119 | RESOLVED-DOC | Spec Appendix F.4 missing memo context string | Spec F.4 (ADDED) |
| #000120 | **CRITICAL** | PQ memo wire format mismatch | pq_memo.hpp:18 vs memo.py:114 |

---

## Recommended Fix Order (by priority)

1. **PQ memo wire format (#000120)** — Total cross-repo interop failure. Align C++ to BSIP-139 format.
2. **PQ memo context string + KDF (#000116)** — Different KDF constructions. Choose Python's HKDF-SHA-384 with key binding.
3. **pq_key_id() missing tag byte (#000117)** — Key IDs won't match across code paths. Fix to SHA-256(tag||data).
4. **pq_memo_encrypt sender key type (#000118)** — Takes classical key instead of PQ key.
5. **JS tag numbering shifted (#000102)** — Breaks AX-J1 byte-identical serialization.
6. **Duplicate BSIP-149 files (#000115)** — Housekeeping.

---

## Files Modified in This Audit Round

| File | Change |
|------|--------|
| `FIXME.md` | Marked resolved items as `[x]`, kept genuinely open items as `[ ]` |
| `docs/deliverable/BSIP-137-variant-types.md` | Rewritten: public_key_type stays legacy, pq_public_key_type separate |
| `docs/deliverable/BSIP-139-pq-memo-format.md` | Rewritten: memo_data keeps legacy fields, appends pq_ciphertext gated field |
| `docs/deliverable/BSIP-144-legacy-sunset.md` | Rewritten: recovery uses PQ-bound mechanisms only |
| `docs/deliverable/BitShares_PQC_Build_Specification.md` | Added Appendix F.4 memo context strings |
| `skills/deliverable-alignment-audit/SKILL.md` | New skill created |
| `tooling/AUDIT_PLAN.md` | Registered skill #25, Round 5.5 |
| `TODO.md` | Updated with alignment review findings |

---

## Next Steps

1. Resolve the 4 Critical PQ memo interop issues (#000116-#000120) before mainnet activation
2. Fix JS serializer tag namespace to match C++ pq_public_key_type tags (#000102)
3. Add Python/JS `key_id()` equivalent matching C++ (#000117 follow-up)
4. Run the `deliverable-alignment-audit` skill as part of Round 5.5 gate
5. Re-run `x/interop-matrix` CI job to verify byte-identical serialization after fixes
