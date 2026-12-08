---
name: pqc-protocol-variant-audit
description: >
  Use when auditing the variant key/signature type adoption (WP-C2,
  S-1/S-2, Plan Tasks 1.3, 1.4): public_key_type and signature_type become
  fc::static_variants with stable tags (0=legacy secp256k1 33B, 1=ML-DSA-87
  2592B, 2=ML-DSA-65 1952B, 3=SLH-DSA 32/64B, 4=SHA-256 commitment 32B),
  authority verification walking any variant mix, account_update accepting
  PQ variants, and the account_migrate_pq operation. Triggers: reviewing
  protocol/types.cpp, protocol/authority.cpp, database evaluators, and
  serialization/JSON round-trip.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Protocol Variant Audit (BTS-PQ-1-A3 Aligned)

## Overview

The central data-structure change of BTS-PQ-1 replaces fixed-size secp256k1
types with versioned variable-type wrappers. This is where most
implementation bugs live. public_key_type and signature_type become
fc::static_variants with tags that are stable forever. ML-DSA has no
public-key recovery: every verification path resolves the public key from
the account authority. Mixed classical/PQ authorities are valid during the
transition; account_migrate_pq atomically updates owner+active+memo in one
transaction, proposal-compatible for multisig.

This skill aligns with **Spec Sections 4.1, 4.2, 4.3, 4.12** and **Plan Tasks 1.3, 1.4, 1.5, 2.2, 2.3, 2.4**.
It covers acceptance gates **AX-R2, AX-R3, AX-R8, AX-R9, AX-R12, AX-R13**.

## When to Use

- Reviewing public_key_type / signature_type static_variant conversion
- Auditing authority verification walking any variant mix
- Checking account_update accepts PQ key variants
- Reviewing account_migrate_pq evaluator (atomic, proposal-compatible)
- Verifying serialization/JSON round-trip for all key/signature-carrying ops
- Checking get_potential_signatures / get_required_signatures /
  get_key_references updated for non-recoverable signatures

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), P2P
handshake (pqc-p2p-transport-audit), or memo format (pqc-memo-registry-audit).

## Rules (no exceptions)

1. **Variant tags are stable forever.** Tag 0 = legacy secp256k1, 1 =
   ML-DSA-87, 2 = ML-DSA-65 (reserved, reject with unsupported_pq_algorithm),
   3 = SLH-DSA, 4 = SHA-256 commitment. No tag is ever reused or renumbered.

2. **No public-key recovery for ML-DSA.** Every verification path resolves
   the public key from the account authority; get_potential_signatures,
   get_required_signatures, get_key_references, signature ordering and
   deduplication rules, and verify_authority all updated.

3. **Mixed authorities valid during transition.** A 3-of-5 multisig can
   rotate members one account_update at a time; legacy owner + PQ active
   is a valid state. But `mixed` classifies as unmigrated for Gate G2.

4. **account_migrate_pq is atomic.** Updates all three authorities plus
   memo key in one transaction; proposal-compatible; weights and
   thresholds unchanged. Refuses accounts with address_auths unless
   `migrate_address_auths=true` and keys are supplied in replacement.

5. **Serialization round-trip is byte-identical.** Golden serialization
   fixtures (shared with JS/Python via x/interop-matrix) round-trip for
   100% of cases carrying keys or signatures.

6. **New address prefixes.** BTSMLD for ML-DSA keys, BTSKEM for ML-KEM
   encapsulation keys, with SHA-384-truncated checksums replacing
   RIPEMD-160 for all new key encodings.

7. **Database schema version bump.** Chainbase object schema changes force
   a database version bump and full replay; PQ-signed checkpoints/snapshots
   published to bound new-node sync time.

8. **Legacy types are frozen.** `public_key_type` = exactly 33 bytes (no
   variant tag, no varint). `signature_type` = exactly 65 bytes. PQ keys
   go in `pq_public_key_type` and `pq_signature_type` only.

9. **Operation tags append only.** New ops at tags 78, 79 only. Historical
   tags 0-77 never move. Fee parameters derive from operation order.

10. **PQ fields append only, gated.** `fc::pq_gated<T>` as last reflected
    field emits zero bytes in legacy format. Never insert mid-struct.

## Checklist (every item, in order)

### 1. public_key_type static_variant

Tags stable (0-4 as above); FC_REFLECT descriptors regenerated for each
variant; JSON and base58 encoders with new prefixes; evidence per variant.
**Plan Task 1.3**

### 2. signature_type static_variant

ML-DSA signature (4627 B) and hybrid_signature (4692 B) variants; no
recovery-id semantics for ML-DSA leg.
**Plan Task 1.4**

### 3. Authority walk accepts any variant mix

verify_authority iterates key_auths without assuming secp256k1; key_lookup
resolves variant public keys; evidence: file:line of the authority walk.
**Plan Task 2.3**

### 4. account_update accepts PQ variants

Owner, active, and memo keys can each independently be legacy or PQ;
threshold/weight semantics unchanged.
**Plan Task 1.4, 2.3**

### 5. account_migrate_pq evaluator

Single apply_operation updates owner+active+memo; wrapped in
database::with_transaction; proposal-compatible; replay-protected via
TaPoS. Refuses address_auths unless flag true and keys supplied.
**Plan Tasks 1.5, 2.6**

### 6. get_potential_signatures / get_required_signatures / get_key_references

Updated for non-recoverable ML-DSA signatures; key references resolved
from authority, not signature recovery.
**Plan Task 2.7**

### 7. HTLC hash variant set

sha1/ripemd160/hash160 rejected for new contracts behind fork gate; sha384
added; existing weak-hash HTLCs migrate or expire by timeout.
**Plan Task 1.4**

### 8. Operation tag table append-only

Tags 0-77 frozen; unblind_to_pq_account_operation at 78,
account_migrate_pq_operation at 79. Fee parameters follow automatically.
Check tooling/check_operation_tags.py passes.
**Plan Task 1.5**

### 9. Serialization/JSON round-trip

Golden fixtures shared with JS/Python; 100% byte-identical round-trip on
every operation carrying keys or signatures; mixed-authority account
(legacy owner, PQ active) signs and verifies end-to-end on private test
chain. tooling/check_wire_fixtures.py passes.
**Plan Task 1.7**

### 10. Database schema version bump

chainbase version incremented to 2; migration/replay path documented;
PQ-signed checkpoint generation and validation present. Opening v1 fails
with database_requires_replay.
**Plan Task 2.4**

### 11. Legacy bytes unchanged with PQ data

For every gated structure: pack_legacy(object_with_pq_data) ==
pack_legacy(object_without_pq_data) byte for byte. Test:
`*legacy_bytes_unchanged*` passes.
**Plan Task 1.6**

### 12. Format-keyed identifier caches

transaction::id(), signed_block_header::id(), signee() cache keyed by
serialization format. Different formats produce different ids.
Test: `transaction_id_is_keyed_by_format` passes.
**Plan Task 1.8**

### 13. Historical blocks serve in recorded format

Pre-activation blocks serve legacy bytes even when current node is in
current format. Test: `pre_activation_block_serves_legacy_bytes` passes.
**Plan Task 1.9**

### 14. Activation latch cannot be cleared

pq_serialization_active parameter once true never returns false.
Committee vote to clear it rejected with pq_serialization_latch.
**Plan Task 1.10**

## Output

```json
{"skill":"pqc-protocol-variant-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PV-01","severity":"Critical|Important|Minor|Note","check":"variant-tags|no-recovery|mixed-authority|migrate-pq|get-signatures|htlc-hash|serialization|schema-bump|legacy-bytes|format-caches|serve-fidelity|latch","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["variants not audited"]}
```

Severity: `Critical` = tag collision/reuse, public-key recovery used for
ML-DSA, account_migrate_pq not atomic, mixed authority verification
incorrect, serialization not byte-identical to fixtures, legacy bytes
changed by PQ field, operation tag moved, latch clearable. `Important` =
HTLC weak-hash gate missing, schema bump without replay path, prefix
checksum mismatch, format cache not keyed. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Any tag number reused for a different algorithm.
- verify_authority assumes secp256k1 key format.
- ML-DSA signature recovery attempted from signature bytes.
- account_migrate_pq not wrapped in with_transaction.
- Serialization differs from golden fixtures on any case.
- Legacy key/signature size > 33/65 bytes.
- Operation tag inserted at 42 (shifts fee_parameters).
- hello_message field order differs from upstream.
- pq_serialization_active can be set to false after being true.