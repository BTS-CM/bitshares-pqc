---
name: pqc-protocol-variant-audit
description: >
  Use when auditing the variant key/signature type adoption (WP-C2,
  S-1/S-2): public_key_type and signature_type become fc::static_variants
  with stable tags (0=legacy secp256k1 33B, 1=ML-DSA-87 2592B,
  2=ML-DSA-65 1952B, 3=SLH-DSA 32/64B, 4=SHA-256 commitment 32B),
  authority verification walking any variant mix, account_update accepting
  PQ variants, and the account_migrate_pq operation. Triggers: reviewing
  protocol/types.cpp, protocol/authority.cpp, database evaluators, and
  serialization/JSON round-trip.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Protocol Variant Audit

## Overview

The central data-structure change of BTS-PQ-1 replaces fixed-size secp256k1
types with versioned variable-type wrappers. This is where most
implementation bugs live. public_key_type and signature_type become
fc::static_variants with tags that are stable forever. ML-DSA has no
public-key recovery: every verification path resolves the public key from
the account authority. Mixed classical/PQ authorities are valid during the
transition; account_migrate_pq atomically updates owner+active+memo in one
transaction, proposal-compatible for multisig.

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
   ML-DSA-87, 2 = ML-DSA-65, 3 = SLH-DSA, 4 = SHA-256 commitment. No tag
   is ever reused or renumbered.
2. **No public-key recovery for ML-DSA.** Every verification path resolves
   the public key from the account authority; get_potential_signatures,
   get_required_signatures, get_key_references, signature ordering and
   deduplication rules, and verify_authority all updated.
3. **Mixed authorities valid during transition.** A 3-of-5 multisig can
   rotate members one account_update at a time; legacy owner + PQ active
   is a valid state.
4. **account_migrate_pq is atomic.** Updates all three authorities plus
   memo key in one transaction; proposal-compatible; weights and
   thresholds unchanged.
5. **Serialization round-trip is byte-identical.** Golden serialization
   fixtures (shared with JS/Python via x/interop-matrix) round-trip for
   100% of cases carrying keys or signatures.
6. **New address prefixes.** BTSMLD for ML-DSA keys, BTSKEM for ML-KEM
   encapsulation keys, with SHA-384-truncated checksums replacing
   RIPEMD-160 for all new key encodings.
7. **Database schema version bump.** Chainbase object schema changes force
   a database version bump and full replay; PQ-signed checkpoints/snapshots
   published to bound new-node sync time.

## Checklist (every item, in order)

1. **public_key_type static_variant.** Tags stable (0-4 as above);
   FC_REFLECT descriptors regenerated for each variant; JSON and base58
   encoders with new prefixes; evidence per variant.
2. **signature_type static_variant.** ML-DSA signature (4627 B) and
   hybrid_signature (4692 B) variants; no recovery-id semantics for
   ML-DSA leg.
3. **Authority walk accepts any variant mix.** verify_authority iterates
   key_auths without assuming secp256k1; key_lookup resolves variant
   public keys; evidence: file:line of the authority walk.
4. **account_update accepts PQ variants.** Owner, active, and memo keys
   can each independently be legacy or PQ; threshold/weight semantics
   unchanged.
5. **account_migrate_pq evaluator.** Single apply_operation updates
   owner+active+memo; wrapped in database::with_transaction;
   proposal-compatible; replay-protected via TaPoS.
6. **get_potential_signatures / get_required_signatures / get_key_references.**
   Updated for non-recoverable ML-DSA signatures; key references resolved
   from authority, not signature recovery.
7. **HTLC hash variant set.** sha1/ripemd160/hash160 rejected for new
   contracts behind fork gate; sha384 added; existing weak-hash HTLCs
   migrate or expire by timeout.
8. **Serialization/JSON round-trip.** Golden fixtures shared with JS/Python;
   100% byte-identical round-trip on every operation carrying keys or
   signatures; mixed-authority account (legacy owner, PQ active) signs and
   verifies end-to-end on private test chain.
9. **Database schema version bump.** chainbase version incremented;
   migration/replay path documented; PQ-signed checkpoint generation and
   validation present.

## Output

```json
{"skill":"pqc-protocol-variant-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PV-01","severity":"Critical|Important|Minor|Note","check":"variant-tags|no-recovery|mixed-authority|migrate-pq|get-signatures|htlc-hash|serialization|schema-bump","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["variants not audited"]}
```

Severity: `Critical` = tag collision/reuse, public-key recovery used for
ML-DSA, account_migrate_pq not atomic, mixed authority verification
incorrect, serialization not byte-identical to fixtures. `Important` =
HTLC weak-hash gate missing, schema bump without replay path, prefix
checksum mismatch. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Any tag number reused for a different algorithm.
- verify_authority assumes secp256k1 key format.
- ML-DSA signature recovery attempted from signature bytes.
- account_migrate_pq not wrapped in with_transaction.
- Serialization differs from golden fixtures on any case.