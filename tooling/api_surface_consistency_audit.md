# API Surface Consistency Audit — PQ-aware discovery & status methods

**Scope:** C++ core (bitshares-core/libraries), JS SDK (bitshares-js/lib), Python SDK (python-bitshares/bitshares), Spec v2.0
Sections 4.14 (API and client contracts, "M.14") and 13.1 (Library Contracts for the UI Rebuild).

**Spec references:**
- Section 13.1: `/workspace/docs/deliverable/BitShares_PQC_Build_Specification_Version_2.0.md:845-861`
- Section 4.14 (M.14): `:1727-1737`
- R13 (API compatibility): `:669`

## Spec-required surfaces (Section 13.1 / 4.14)

| # | Method | Spec return / behavior | Spec line |
|---|--------|----------------------|-----------|
| 1 | `getProtectionStatus()` | authority_class (`classical-only`\|`mixed`\|`pq-only`\|`and-hybrid`), deadline, is_protected | 13.1:854; M.14:1734 |
| 2 | `getSchemeStatus()` | enabled PQ schemes, disabled schemes, emergency sunset flag | 13.1:856; M.14:1734 |
| 3 | `getAnchorStatus()` | anchor state, history root, sync source | 13.1:853; M.14:1734 |
| 4 | `get_required_signatures_pq` | PQ-aware signature discovery | 13.1:848; M.14:1731; R13:669 |
| 5 | `get_potential_signatures_pq` | PQ-aware potential signatures | 13.1:848; M.14:1731; R13:669 |
| 6 | `verify_account_authority` | accepting PQ keys | 13.1:848; M.14:1731; R13:669 |
| 7 | `add_pq_signature` | attach PQ signature to transaction | R13 new-capability doctrine; 13.1:847 |
| 8 | `create_witness_pq` / `update_witness_pq` | new capability names (not arity changes) | 13.1:847; M.14:1730 |
| 9 | `import_key` / `importKey` | PQ memo key import reports as account's own | 13.1:860; M.14:1737 |

---

## Finding 1 — getProtectionStatus() — MISSING from all three surfaces

Spec (13.1:854, M.14:1734): client libraries expose `getProtectionStatus()` returning authority class, deadline, and whether the account is protected.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `getProtectionStatus` in `libraries/` |
| JS SDK | No | — | No `getProtectionStatus` in `bitshares-js/lib/` |
| Python SDK | No | — | No `getProtectionStatus` in `python-bitshares/bitshares/` |

**Mismatch:** Absent from all three. The status surfacing required by Section 13.1 / 4.14 is not implemented anywhere.

---

## Finding 2 — getSchemeStatus() — MISSING from all three surfaces

Spec (13.1:856, M.14:1734): client libraries expose `getSchemeStatus()` returning enabled PQ schemes, disabled schemes, and the emergency sunset flag.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `getSchemeStatus` in `libraries/` |
| JS SDK | No | — | No `getSchemeStatus` in `bitshares-js/lib/` |
| Python SDK | No | — | No `getSchemeStatus` in `python-bitshares/bitshares/` |

**Mismatch:** Absent from all three.

---

## Finding 3 — getAnchorStatus() — MISSING from all three surfaces

Spec (13.1:853, M.14:1734): client libraries expose `getAnchorStatus()` returning anchor state, history root, and sync source.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `getAnchorStatus` in `libraries/` |
| JS SDK | No | — | No `getAnchorStatus` in `bitshares-js/lib/` |
| Python SDK | No | — | No `getAnchorStatus` in `python-bitshares/bitshares/` |

**Mismatch:** Absent from all three. (Note: C++ core computes state hashes / anchors at consensus level per WP-C3 task 3.3, but no client-facing `getAnchorStatus` API exists.)

---

## Finding 4 — getRequiredSignaturesPQ / get_required_signatures_pq — PARTIAL, name + RPC mismatch

Spec (13.1:848, M.14:1731, R13:669): PQ-aware discovery method `get_required_signatures_pq` must exist.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No (PQ variant) | — | Legacy `get_required_signatures` RPC exists; no `get_required_signatures_pq` |
| JS SDK | Yes (camelCase alias) | `lib/chain/src/TransactionBuilder.js:731` | `getRequiredSignaturesPq(available_keys)` delegates to legacy `get_required_signatures` RPC (`TransactionBuilder.js:707`); not a distinct PQ-aware RPC; name is camelCase, not spec's snake_case `get_required_signatures_pq` |
| Python SDK | No | — | No `get_required_signatures_pq` in `transactionbuilder.py` |

**Mismatches:**
- JS uses `getRequiredSignaturesPq` (camelCase) instead of `get_required_signatures_pq` (snake_case). JS convention, but diverges from spec naming.
- JS method is a thin alias to the legacy `get_required_signatures` RPC (`TransactionBuilder.js:731-733`), not a distinct PQ-aware discovery path.
- Python entirely missing.
- C++ entirely missing the PQ-specific variant.

---

## Finding 5 — getPotentialSignaturesPQ / get_potential_signatures_pq — MISSING PQ-aware variant

Spec (13.1:848, M.14:1731, R13:669): PQ-aware `get_potential_signatures_pq` must exist.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `get_potential_signatures_pq` |
| JS SDK | Legacy only | `lib/chain/src/TransactionBuilder.js:693` | `get_potential_signatures()` calls legacy `get_potential_signatures` + `get_potential_address_signatures` RPCs; no PQ-aware variant (`getPotentialSignaturesPq` absent) |
| Python SDK | No | — | No `get_potential_signatures_pq` |

**Mismatch:** PQ-aware potential-signature discovery absent from all three; JS has only the legacy `get_potential_signatures` (`TransactionBuilder.js:693`).

---

## Finding 6 — verifyAccountAuthority / verify_account_authority — C++ legacy only, not PQ-aware; missing from JS/Python

Spec (13.1:848, M.14:1731, R13:669): `verify_account_authority` accepting PQ keys.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | Yes (legacy) | `libraries/app/include/graphene/app/database_api.hpp:1297`; `libraries/app/database_api.cpp:2646` | Signature: `verify_account_authority(const string&, const flat_set<public_key_type>&)`. Takes `public_key_type` (legacy secp256k1); not PQ-aware. Tests: `tests/tests/database_api_tests.cpp:1615` |
| JS SDK | No | — | No `verifyAccountAuthority` / `verify_account_authority` in `lib/` |
| Python SDK | No | — | No `verify_account_authority` in `bitshares/` |

**Mismatch:** C++ version accepts legacy `public_key_type` only (not PQ keys); entirely absent from JS and Python SDKs.

---

## Finding 7 — add_pq_signature — PRESENT and consistent in JS and Python; missing from C++ core

Spec intent (R13 new-capability doctrine; 13.1:847): attach PQ signature to transaction, stored separately from legacy signatures.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `add_pq_signature`; PQ signatures wire format lands with WP-C2 (per JS comment at `TransactionBuilder.js:763`) |
| JS SDK | Yes | `lib/chain/src/TransactionBuilder.js:767` | `add_pq_signature(signature)`; requires `SignatureVariant` instance (`TransactionBuilder.js:768-769`); appends to `this.pq_signatures` (`TransactionBuilder.js:774`) |
| Python SDK | Yes | `bitshares/transactionbuilder.py:83` | `add_pq_signature(self, signature)`; requires `SignatureVariant` (`transactionbuilder.py:90-91`); appends to `self.pq_signatures` (`transactionbuilder.py:94`) |

**Match:** JS and Python are consistent with each other (type-guard on `SignatureVariant`, separate storage). **Mismatch:** C++ core has no equivalent; PQ signature attachment is not wired into the C++ transaction builder / signing path.

Supporting variant types exist:
- JS: `lib/ecc/src/PublicKeyVariant.js:92`, `lib/ecc/src/SignatureVariant.js:49`
- Python: `bitsharesbase/pq/variants.py` (imported at `transactionbuilder.py:12`)

---

## Finding 8 — create_witness_pq / update_witness_pq — MISSING from all three surfaces

Spec (13.1:847, M.14:1730): new capability uses new names (`create_witness_pq`, `update_witness_pq`); not arity changes.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | No | — | No `create_witness_pq` / `update_witness_pq` in `libraries/` |
| JS SDK | No | — | No `create_witness_pq` / `update_witness_pq` in `lib/` |
| Python SDK | No | — | No `create_witness_pq` / `update_witness_pq` in `bitshares/` |

**Mismatch:** Absent from all three. These witness PQ operation variants are not yet implemented in any surface.

---

## Finding 9 — import_key / importKey — classical legacy only in C++; PQ memo-key import missing everywhere

Spec (13.1:860, M.14:1737): importing an account's own PQ memo key reports it as the account's own, matching classical `import_key` behavior.

| Surface | Defined? | File:line | Notes |
|---------|----------|-----------|-------|
| C++ core | Yes (classical WIF only) | `libraries/wallet/include/graphene/wallet/wallet.hpp:646`; `libraries/wallet/wallet.cpp:608`; `libraries/wallet/wallet_api_impl.hpp:187`; `libraries/wallet/wallet_sign.cpp:493` | `import_key(string account_name_or_id, string wif_key)` — legacy secp256k1 WIF import; no PQ memo-key import reporting as account's own |
| JS SDK | No | — | No `import_key` / `importKey` in `lib/` |
| Python SDK | No | — | No `import_key` / `importKey` in `bitshares/` |

**Mismatch:** Classical `import_key` exists only in C++ (WIF-based). PQ memo-key import that reports the key as the account's own is missing from all three; JS and Python have no `import_key` at all.

---

## Summary matrix

| Method | C++ core | JS SDK | Python SDK | Spec match |
|--------|----------|--------|------------|------------|
| getProtectionStatus | ✗ | ✗ | ✗ | ❌ missing everywhere |
| getSchemeStatus | ✗ | ✗ | ✗ | ❌ missing everywhere |
| getAnchorStatus | ✗ | ✗ | ✗ | ❌ missing everywhere |
| get_required_signatures_pq | ✗ | ▲ camelCase alias, legacy RPC | ✗ | ❌ name/RPC mismatch; py missing |
| get_potential_signatures_pq | ✗ | ✗ (legacy only) | ✗ | ❌ missing everywhere |
| verify_account_authority (PQ) | ▲ legacy only | ✗ | ✗ | ❌ not PQ-aware; js/py missing |
| add_pq_signature | ✗ | ✓ | ✓ | ⚠ js/py consistent; cpp missing |
| create_witness_pq / update_witness_pq | ✗ | ✗ | ✗ | ❌ missing everywhere |
| import_key (PQ memo, own) | ▲ classical WIF only | ✗ | ✗ | ❌ PQ memo import missing everywhere |

✓ = present and spec-consistent | ▲ = present but not spec-conformant | ✗ = absent

## Primary gaps requiring implementation

1. **Status discovery APIs** (`getProtectionStatus`, `getSchemeStatus`, `getAnchorStatus`) are unimplemented in C++ core, JS, and Python — Section 13.1 / 4.14 requires all three client libraries to expose them.
2. **PQ-aware signature discovery** (`get_required_signatures_pq`, `get_potential_signatures_pq`) exists only as a camelCase JS alias delegating to the legacy RPC; Python and C++ lack it entirely.
3. **`verify_account_authority`** is C++ legacy-only (secp256k1 `public_key_type`); absent from JS and Python; not PQ-aware.
4. **`add_pq_signature`** is implemented and consistent in JS (`TransactionBuilder.js:767`) and Python (`transactionbuilder.py:83`) but has no C++ core counterpart.
5. **New capability names** (`create_witness_pq`, `update_witness_pq`) and **PQ memo-key `import_key` reporting as account's own** are unimplemented everywhere.
