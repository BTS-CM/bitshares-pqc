# BTS-PQ-1-A3 Consolidated Repair and Hardening Specification

**Status:** Final draft for cross-model review (Qwen 4, GLM 5.4)
**Revision:** 1.1
**Date:** 2026-12-08
**Supersedes as a merged text:** BTS-PQ-1-A1 (pi314x repository adoption) and BTS-PQ-1-A2 (bitshares-core PR #2869 adoption)
**Originals retained unaltered:** `Comparison Spec vs Pi314.md`, `Comparison Spec vs Core Pull 2869.md`
**Base specification:** `BitShares_PQC_Build_Specification.md`, Revision 1.0, December 2026

**Revision 1.1 changes, quoted against 1.0:** the authority class table drops `pq-capable` because it duplicated `mixed` and `and-hybrid` and would double-count on the migration dashboard. The 256-bit identifier floor now names the identifiers it covers instead of claiming every PQ-era reference, because changing block, transaction and object ids breaks replay. D0 now records that the fee-parameter variant moves with the operation table. D12 now records the `hello_message` field-order break. The witness packer note is corrected: reflection plus a gated field is sufficient, and `GRAPHENE_EXTERNAL_SERIALIZATION` does not enumerate fields by hand.

---

## 0. Reading rules and precedence

This document merges two amendments into one normative repair specification. It does not replace the base specification. It amends the base specification at the sections listed in Section 8.

The precedence order is:

| Rank | Source | Role |
|---|---|---|
| 1 | External standards (FIPS 203/204/205, SP 800-208, SP 800-227, SP 800-56C, CNSA 2.0, IR 8547) | Binding. A conflict produces a deviation note in the branch README. |
| 2 | Base specification BTS-PQ-1 Revision 1.0 | Program policy, algorithm selection, economics, governance model. |
| 3 | Amendment A2, derived from bitshares-core PR #2869 and its review record | Later guidance. Qwen 4 wrote it with knowledge of the pi314x repository. It wins over A1 where the two differ. |
| 4 | Amendment A1, derived from pi314x/bitshares-core and pi314x/bitshares-fc | Mechanism source. Adopted where A2 is silent. |
| 5 | This merged document, BTS-PQ-1-A3 | Wins over A1 and A2 only where it records an explicit adjudication in Section 2 or Section 8. |

Three consequences follow from the user's note that Qwen 4 wrote the 2869 analysis while aware of the pi314x document:

1. The 2869 doctrine on wire gating, activation, migration metrics, API compatibility, memo correctness, conformance and replay is the later position. Where A1 and A2 conflict, A2 wins.
2. A1 remains the source for mechanisms A2 does not cover: constant-time legacy ECDH, the canonical state anchor, the ECDSA canary, formal models, governance invariants, KDF tiers, hash-family separation, the protected profile, citation discipline and the security-target statement.
3. Neither amendment saw the current build. Section 3 records defects found in this repository. Where a defect contradicts an amendment assumption, Section 3 wins for the repair plan.

### 0.1 Binding invariants

These five invariants are quoted in every branch README touched by this program.

1. **Format invariant.** A value that depends on the serialization format MUST be computed under the format that corresponds to the item being handled, at the moment it is handled, and MUST NOT be captured or cached under any other format.
2. **Protection invariant.** A post-quantum key added alongside a still-sufficient classical path is not protection. Only a configuration in which classical material alone cannot satisfy the authority changes the security property.
3. **Exit invariant.** Hardening work MUST NOT delay the exit from secp256k1. If a hardening branch and the consensus signature path compete for the same reviewer or the same fork window, the signature path wins and the hardening branch slips to a later fork.
4. **Evidence invariant.** No branch may claim a green suite against an unpublished submodule, an unmerged fork, or a build that does not reproduce from a clean clone.
5. **Review invariant.** No cryptographic or consensus commit authored by an agent may merge without review by two named humans. The reviewers are recorded in the commit trailer.

### 0.2 RFC 2119

The keywords MUST, MUST NOT, REQUIRED, SHOULD, SHOULD NOT, MAY and OPTIONAL are binding as defined in RFC 2119.

---

## 1. Purpose and verdict

The program keeps the base specification's algorithm selection and governance model. It adopts engineering mechanisms from both reviewed artifacts and rejects their policy errors.

### 1.1 Kept from the base specification

- ML-DSA-87 for consensus signatures and value-bearing authorities.
- ML-KEM-1024 for memo key establishment and P2P key establishment.
- ML-DSA-65 only as an opt-in non-CNSA cost tier.
- SLH-DSA only as an opt-in agility escape hatch, never as a default authority.
- AES-256-GCM, SHA-384, HKDF-SHA-384, Argon2id.
- Brainkey-compatible PQ key derivation with an independent-entropy option.
- Confidential-operation deprecation with a governed 12-month exit window.
- Gate G1 readiness, not a calendar date.
- LMS plus ML-DSA-87 release signing.
- Client-library revival with named maintenance owners.

### 1.2 Adopted from A1 (pi314x repository)

- Constant-time legacy ECDH shipped before any fork.
- Canonical encoding uniqueness and rejection of overlong varints.
- Two independent verifiers with disagreement telemetry.
- Canonical state hash and post-quantum history anchor.
- ECDSA canary with an emergency sunset path.
- Hash-family separation and a 256-bit identifier floor for new-era references.
- Consensus-enforced governance invariants that a parameter vote cannot lower.
- Formal models cross-checked by two implementations.
- Tiered Argon2id floors, an 80-bit entropy floor and account-bound salts.
- A published security-target statement and a retraction log.
- Human review gate and append-only adversarial review log.
- Minimal-first fork ladder and the rule that hardening never delays the exit.

### 1.3 Adopted from A2 (PR #2869 doctrine)

- Format gating with zero-byte legacy emission, not a version field.
- Hand-written binary packers for genesis-era structures.
- Append-only operation, object and reflected-field discipline.
- Format-tagged caches and explicit format at every thread boundary.
- Historical block and transaction serving fidelity.
- Two-phase activation with a latched committee parameter.
- No double payment of public keys in signature envelopes.
- Exact-length checks and cheap checks before expensive verification.
- Per-surface algorithm pinning.
- Four authority classes and a corrected Gate G2 metric.
- Address-authority inventory and migration.
- API arity preservation and PQ-aware discovery methods.
- Fail-closed PQ memos and bidirectional P2P KEM.
- Signature-generation reproduction, tampered vectors and implicit-rejection tests.
- Recorded-id replay, the activation-window test and full-suite merge gates.
- Status ledger, correction log and diff-scope discipline.

### 1.4 Rejected

The full reject list is in Section 10. The headline rejects are:

- ML-DSA-65 and ML-KEM-768 as the target suite.
- Mandatory dual-family ML-DSA plus SLH-DSA for every authority.
- SLH-DSA in the default consensus path.
- Embedded public keys in every signature.
- A version field on genesis-era structures.
- Single-direction ML-KEM in the P2P handshake.
- Recovery by classical proof of possession after the break.
- P2P off by default with no negotiation.
- "Hashing needs no action" for RIPEMD-160 HTLC hashes.
- Personal-fork submodule pins and green claims against unpublished dependencies.

---

## 2. Adjudications between A1 and A2

A2 is the later guidance. This section records every point where the two amendments overlap and the merged position.

| Topic | A1 position | A2 position | Merged position |
|---|---|---|---|
| Wire format | Canonical parsing and uniqueness; does not change S-3's version field | Replaces the version field with `pq_format` and `pq_gated`, zero legacy bytes, hand-written packers | A2 wins. No version field. Gated fields only. |
| Activation | Three-fork ladder with a single compile-time gate | Two-phase activation with a compile-time floor and a latched committee parameter | A2 wins for the mechanism. A1's fork split is retained as the release ladder, not as the activation mechanism. |
| Signature envelope | Commitment mode carries a revealed key | Envelope carries `key_ref`; no embedded key in full-key mode; full key only in commitment mode | A2 wins. A1's reveal rules become the commitment-mode appendix. |
| Migration metric | Does not redefine Gate G2 | Counts only `pq-only` and `and-hybrid`; `mixed` counts as unmigrated | A2 wins. |
| P2P | Hybrid KEM but does not specify directionality | Bidirectional KEM, canonically ordered by public key | A2 wins. A1's canary and downgrade language is retained. |
| KDF | 64 MiB light, 256 MiB high value, 80-bit entropy, account-bound salt | Silent on KDF tiers; adds independent-entropy path and single-seed risk statement | A1 wins on tiers. A2 wins on the independent-entropy requirement. Both apply. |
| Hash family | Family separation, dual-family recovery commitments, 256-bit identifier floor | Silent | A1 applies. |
| State anchor | Normative `state_hash`, exclusions, snapshot point, history root | Silent, but requires recorded-id replay | Both apply. The anchor is a Fork 1 condition. Replay is the evidence gate. |
| Canary | Published-seed ECDSA canary and emergency sunset | Silent | A1 applies. |
| Formal models | Python BFS plus TLA+/TLC cross-check | Silent | A1 applies. A2's migration and reveal races are added to the model scope. |
| Governance invariants | Consensus-enforced floors on agility | Silent | A1 applies. |
| Protected profile | Opt-in Fork 2 profile | Different migration ladder and witness deadline | Both apply. A1's profile is optional. A2's ladder is the default path. |
| Client work | J6/P5: canonical parse, no-downgrade, KDF tiers, canary, three new surfaces | J7/P6: fee-schedule serialization, proposal correctness, governance path, envelope, pinning, weight accumulator, memo import | Merge into one client package per repo. All items are required. A2's governance path is the higher priority because it blocks activation by vote. |
| Recovery | Protected-profile recovery key is a commitment; contest freezes | Recovery must not rest on classical proof; deadline binds regardless of adoption | Both apply. A1 supplies the mechanism; A2 supplies the post-break rule. |
| Assurance | Two-human gate, review log, nightly CI, zeroization | Status ledger, correction log, diff-scope audit | Merge. All apply. |

One conflict is not decidable from the documents alone: the IR 8547 citation status. A1 says final, October 27, 2026. The pi314x repository says initial public draft, November 2024. The merged specification does not assert either. Task R20 resolves the citation against a dated primary source and files a deviation note if the claim cannot be substantiated.

---

## 3. Current build baseline and defects

This section records what the repository actually contains at the start of the repair. The evidence column names the file that establishes the defect. These findings are the reason the repair plan starts with wire integrity, not with new features.

| ID | Defect | Evidence | Severity | Owning package |
|---|---|---|---|---|
| D0 | `unblind_to_pq_account_operation` was inserted at operation tag 42, shifting every later operation tag by one. The fee-parameter variant derives its tags from the operation order, so the shift also corrupts the encoding of historical `fee_schedule` objects in chain state, not only transactions | `libraries/protocol/include/graphene/protocol/operations.hpp` lines 98-99 show tag 42 twice; `libraries/protocol/include/graphene/protocol/fee_schedule.hpp` lines 29-35 derive `fee_parameters` from `operation` | P0 | R3 |
| D1 | `public_key_type` was converted to a reflected `static_variant`, so a legacy key now packs a tag and a varint length instead of 33 bytes | `libraries/protocol/include/graphene/protocol/types.hpp` line 374; `libraries/fc/include/fc/io/raw.hpp` line 882 | P0 | R3 |
| D2 | `signature_type` was converted to `static_variant<compact_signature, hybrid_signature>`, so a legacy 65-byte signature now packs a tag and a length | `libraries/protocol/include/graphene/protocol/types.hpp` line 312 | P0 | R3 |
| D3 | PQ keys cannot be ordered, hashed into an address, or JSON-serialized; `operator<` calls `address()`, which casts to secp256k1 | `libraries/protocol/types.cpp` lines 67-91; `libraries/protocol/address.cpp` line 71 | P0 | R8 |
| D4 | PQ signature verification is absent. `get_signature_keys` recovers only secp256k1 keys; the ML-DSA leg of a hybrid signature is never verified; a PQ-only authority cannot authorize a transaction | `libraries/protocol/transaction.cpp` lines 363-400 | P0 | R8 |
| D5 | Witness PQ signing is absent. `signed_block_header::sign` produces only a compact signature; no block validation rule requires the PQ leg | `libraries/protocol/block.cpp` lines 73-87; `libraries/chain/db_block.cpp` lines 426-510 | P0 | R8 |
| D6 | The core has no PQ memo path. `memo_data` carries only legacy `from`, `to`, `nonce`, `message` | `libraries/protocol/include/graphene/protocol/memo.hpp` | P0 | R11 |
| D7 | PQ types are reflected as `vector<char>`, so unpack reads an attacker-controlled length and allocates before any exact-size check | `libraries/fc/include/fc/crypto/pq_types.hpp` line 50; `libraries/fc/include/fc/crypto/mldsa.hpp` line 92 | P0 | R2 |
| D8 | `account_migrate_pq` replaces the authority without refusing or preserving the account's current `address_auths`; the assertion checks the new authority, which is not the account's current state | `libraries/chain/account_evaluator.cpp` lines 442-485 | P0 | R12 |
| D9 | The full test suite does not build. `chain_test` fails on `operation_printer.cpp` public-key conversions and ambiguous `optional` in `wallet.hpp` | Build output, 2026-12-08 | P0 | R0 |
| D10 | Argon2id exists only at 64 MiB and the OpenSSL backend throws at runtime | `libraries/fc/include/fc/crypto/argon2id.hpp`; `libraries/fc/src/crypto/argon2id.cpp` | P1 | R21 |
| D11 | Legacy ECDH uses variable-time `secp256k1_ec_pubkey_tweak_mul` | `libraries/fc/src/crypto/elliptic_secp256k1.cpp` lines 83-91 | P0 pre-fork | R0 |
| D12 | Two P2P defects. The handshake is classical ECDH only, with no ML-KEM encapsulation and no transcript signature. Separately, `hello_message` replaced the upstream `signed_shared_secret` field with a `static_variant` named `signed_signature` and inserted `pq_memo_key` in the middle of the reflected field order, so a legacy node reads the PQ tag byte as its signature or chain id and drops the connection | `libraries/net/stcp_socket.cpp` lines 63-68; `libraries/net/core_messages.cpp` lines 75-84 | P0 | R11 |
| D13 | Missing state anchor, canary, formal model, dual verifier, governance floor, fork ladder, and security-target statement | Repository search, 2026-12-08 | P0/P1 | R7, R10, R14, R17-R20, R22 |

### 3.1 Why D1, D2 and D4 are the critical path

D1 and D2 make the current binary unable to read a historical block that contains a public key, a signature, a memo, or a witness operation. The first affected byte is the extra static-variant tag. A legacy authority packs a key as 33 bytes. The current code packs a tag byte, a varint length, and then the key. A legacy transaction signature packs 65 bytes. The current code packs a tag byte and a length before the signature. A node built from this tree cannot replay mainnet from genesis.

D4 makes the new path unusable in the other direction. A PQ-only account stores its key in `authority.key_auths`, which is a `flat_map<public_key_type, weight_type>`. Inserting a PQ key calls `operator<`, which calls `address()`, which calls `operator fc::ecc::public_key_data()`, which throws for any non-secp256k1 tag. Even if the key were inserted, `get_signature_keys` never returns a PQ key, so `check_authority` cannot match it.

The repair therefore has two directions. It must restore the legacy wire format exactly, and it must complete the PQ path end to end. Neither direction is optional. A build that only restores legacy bytes is not post-quantum. A build that only completes PQ verification still cannot replay history.

---

## 4. Target architecture

### 4.1 Wire format gating

`fc::raw::pq_format` has two values: `legacy` and `current`. It is a thread-local defaulting to `legacy`. `fc::raw::scoped_pq_format` sets it for a scope and restores the prior value.

`fc::pq_gated<T>`:

- In `legacy`, packs zero bytes and unpacks zero bytes. It leaves the field empty even when the in-memory object holds PQ data.
- In `current`, packs and unpacks `T` normally.
- Exposes `valid()` and an explicit `operator bool`.
- Is always the last field of a reflected structure, unless the structure has a hand-written packer.
- Is never used to gate a field that already exists in a genesis-era structure.

The format is set explicitly at every thread boundary:

- block application,
- P2P receive,
- P2P broadcast,
- witness plugin before `generate_block()` advances head,
- database API thread,
- network broadcast API thread.

Decode never consults chain state. It decides by byte-exact buffer consumption and the recorded id. A block whose bytes consume exactly under one format and not the other is unambiguous. If both formats consume exactly, the recorded id decides. A format mismatch MUST NOT be treated as a corrupt index and MUST NOT truncate the database.

### 4.2 New gated fields, not mutated genesis types

The following table is normative. It replaces the current in-place conversion of genesis-era types.

| Structure | Existing field, unchanged | New gated field | Notes |
|---|---|---|---|
| `authority` | `key_auths` (`flat_map<public_key_type, weight_type>`) | `pq_key_auths` (`flat_map<pq_public_key_type, weight_type>`) | `address_auths` and `account_auths` unchanged. |
| `account_options` | `memo_key` (`public_key_type`) | `pq_memo_key` (`pq_public_key_type`) | A PQ-only account sets the legacy memo key to null. |
| `memo_data` | `from`, `to`, `nonce`, `message` | `pq_ciphertext` (`vector<char>`) | The PQ payload carries a version, a recipient key id, a sender key id, an ephemeral KEM key and the AEAD output. |
| `signed_transaction` | `signatures` (`vector<fc::ecc::compact_signature>`) | `pq_signatures` (`vector<pq_signature_type>`) | The legacy vector stays exactly 65 bytes per signature. |
| `signed_block_header` | `witness_signature` (`fc::ecc::compact_signature`) | `witness_pq_signature` (`pq_signature_type`) | The legacy block header stays byte-identical. |
| `witness_create_operation` | `block_signing_key` | `new_pq_signing_key` | Hand-written `pack`/`unpack`. |
| `witness_update_operation` | `new_signing_key` | `new_pq_signing_key` | Hand-written `pack`/`unpack`. |
| `chain_parameters.extensions` | existing extensions | `pq_*` fields | Each field gated and appended. |
| `account_migrate_pq_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | New operation, not genesis-era. Accepted only after activation. |
| `unblind_to_pq_account_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | Move from tag 42 to the end of the operation list before any release. |

The old `public_key_type` remains the 33-byte secp256k1 wrapper. `pq_public_key_type` is a new type with stable tags:

| Tag | Type | Length |
|---|---|---|
| 0 | ML-DSA-87 public key | 2592 |
| 1 | ML-DSA-65 public key | 1952 |
| 2 | SLH-DSA public key | variable, exact per parameter set |
| 3 | SHA-256 key commitment | 32 |

The tag values are stable forever. They are not the same namespace as the operation tags or the old `public_key_type` tags. The old tag 0 remains secp256k1 in `public_key_type` and never appears in `pq_public_key_type`.

`pq_public_key_type` provides:

- total order by tag, then by raw bytes,
- base58 with the `BTSMLD` prefix and a SHA-384-truncated checksum,
- JSON string form,
- exact-length validation before allocation,
- a `key_id()` function returning a 32-byte hash of the canonical encoding.

`pq_signature_type` provides:

- tag 0 ML-DSA-87 signature, exact 4627 bytes,
- tag 1 ML-DSA-65 signature, exact 3309 bytes,
- tag 2 SLH-DSA signature, exact per parameter set,
- tag 3 hybrid signature, exact 4692 bytes, layout `[65-byte compact][4627-byte ML-DSA-87]`,
- no public key embedded,
- exact-length validation at the verifier entrance.

### 4.3 Signature envelope

A PQ signature envelope carries:

```
{ algorithm_tag, key_ref, signature_bytes }
```

`key_ref` is a varuint index into the authority's `pq_key_auths` list, ordered by key id, or a 32-byte key id. The authority list is canonical and committed to state. The envelope MUST NOT re-embed a key that the authority already holds. Full-key embedding is permitted only in commitment mode.

Validation order at the evaluator boundary:

1. Check the signature count against the authority membership limit.
2. Check the total PQ signature byte budget.
3. Resolve the key reference against the authority.
4. Check the exact length for the declared algorithm.
5. Run the structural checks.
6. Run the expensive cryptographic verification.

An over-length, under-length, wrong-algorithm or duplicate signature is rejected before verification. A transaction with a small body and ten thousand declared signatures is rejected cheaply.

Deduplication is defined on the canonical key identity, not on a struct with unused fields. Any field that participates in identity, ordering or the wire format MUST participate in verification and the canonical text encoding, or it is deleted.

### 4.4 Hybrid verification

A hybrid signature requires both legs:

- The classical leg is a 65-byte compact secp256k1 signature over the transaction digest.
- The PQ leg is an ML-DSA-87 signature over a domain-separated digest that binds the chain id, the transaction digest, the classical signature bytes and the key id.
- Both legs are verified. A missing, malformed or mismatched leg rejects the signature.
- The PQ public key is resolved from the authority, never recovered from the signature.

A mixed authority where classical keys alone reach threshold is not protection. It is classified as `mixed` and counts as unmigrated for Gate G2.

### 4.5 Activation

Activation has two phases:

1. A compile-time floor `HARDFORK_BTS_PQ_1_TIME`, guarded by `#ifndef` so a devnet can override it without editing the file.
2. A committee parameter `pq_serialization_active` of type `optional<bool>`, defaulting to unset, settable in genesis `initial_parameters.extensions`.

The parameter latches. Once true, a committee update MUST NOT set it false or clear it. Reverting the format is its own hardfork, not a toggle.

The serialization format decision MUST derive from on-chain state. The hardfork time is recorded in chain state at genesis or activation. A compile-time constant may remain as the floor, but it MUST NOT be the only source of the format decision. Where a compile-time constant remains, the database version and the peer handshake carry a format fingerprint so mismatched binaries fail with an explicit diagnostic instead of `unlinkable_block_exception`.

Devnet documentation records the date a chain was built with alongside its genesis file.

### 4.6 State anchor

A PQ-signed snapshot without a canonical state definition is a network-split generator. The repair adds a normative companion specification for `state_hash`.

`state_hash` is computed over:

- the exact object set in protocol space `1.x.x` and implementation space `2.x.x`,
- at a defined snapshot point relative to block boundaries and pending operations,
- with an explicit exclusion table.

Minimum exclusions, each with a reason:

- `1.11.x operation_history`,
- `2.7.x transaction_history`,
- `2.9.x account_history`,
- every object whose presence depends on node-local configuration.

`v1_history_root` is computed over pre-fork blocks. Both values are emitted in the first post-quantum-signed block at least ten minutes after fork activation, signed by the witness PQ keys. Hard-coded checkpoints ship in the release and are updated by governance.

Two independent serializers compute `state_hash` in CI and MUST agree byte for byte. A node that syncs from a snapshot plus an anchor MUST reach the same head as a full-replay node.

### 4.7 Memo correctness

- **Fail closed.** If PQ memo encryption throws, the operation fails. It MUST NOT fall back to a classical memo when the recipient published a PQ memo key.
- **Sender-read asymmetry.** ML-KEM is not commutative. A sent PQ memo cannot be re-read from chain by the sender. The wallet either encapsulates to the sender as well or keeps a local plaintext copy. Plaintext MUST NOT be written on chain.
- **Activation-aware path selection.** A hybrid memo written while the ciphertext field is still stripped on the wire is unreadable forever. The wallet checks activation before choosing the hybrid path.
- **Secret before broadcast.** PQ memo key generation persists the secret to the wallet file before broadcasting the account update, with a backup command.
- **Legacy byte identity.** Legacy memo derivation stays byte-identical for classical recipients.
- **P2P bidirectional KEM.** The handshake combines ECDH with both directions' ML-KEM shared secrets, ordered canonically by public key. A single-direction construction gives the two peers different keys.
- **Mixed mesh.** A PQ-enabled node still peers with a legacy node. The 5000-5099 negotiation range is tested against the failure mode where PQ is enabled with no negotiation.

### 4.8 Wallet and KDF

| Tier | Argon2id memory | Time cost | Parallelism | Password entropy floor |
|---|---|---|---|---|
| Browser and low value | 64 MiB | 3 | 1 | 12 characters minimum, unchanged |
| High value and protected profile | 256 MiB | 3 | 1 | 80 bits, enforced at wallet creation |

The salt is domain-separated and includes the account identifier, for example `"BTS-PQ-LIGHT/v1/" || account`, so the same password never yields the same seed across accounts. Cross-repo golden vectors cover every tier.

Brainkey derivation remains the default. The program also supports an independent-entropy path. The documentation states the residual risk: one seed compromise loses both families, and the two legs of a hybrid signature are not independent against seed compromise.

Expanded PQ key material is wiped after use. A test asserts the wipe is not optimized away.

### 4.9 Hash families and identifiers

- HKDF-SHA-384 remains the primary KDF for CNSA alignment. Where the pi314x repository uses HKDF-SHA-512, the deviation is recorded once in BSIP-139.
- Key commitments and the hash-based signature family MUST NOT rest on the same hash family. If SLH-DSA-SHA2 parameters are enabled, key commitments use the SHA-3 family, and vice versa. The pairing is recorded in the CBOM.
- Recovery commitments hash with both families, concatenated and domain-separated, so one hash break does not forge a recovery.
- Identifiers introduced by this program, meaning key ids, memo envelope ids, anchor roots, recovery commitments and scheme tags, are at least 256 bits. Legacy consensus identifiers, meaning block id, transaction id, account id and object id, keep their historical width because changing them breaks replay and every stored reference. The residual 80-bit collision bound on the legacy identifiers is recorded in the security target and in BSIP-151. RIPEMD-160 MUST NOT be the sole reference for a new identifier.
- `fc::sha1`, `sha224` and `ripemd160` are audited and removed from every consensus-facing path. The RIPEMD-160 HTLC preimage analysis stands.

### 4.10 Governance invariants

The following are consensus-enforced invariants that chain parameters and BSIP votes cannot lower:

1. `disabled_pq_schemes` MUST NOT disable the last remaining approved PQ family for value-bearing authorities. A parameter change that would do so is rejected at evaluation.
2. After sunset T, no parameter change or vote may re-enable an authority satisfiable by ECDSA alone.
3. For accounts under a protected profile, no parameter change may bypass the owner-change delay or the recovery contest window.
4. Disabling a scheme MUST NOT strand funds. A disabled scheme remains verifiable for a governance-published migration window, and accounts holding it get a forced-migration path rather than a freeze.
5. An invariant test suite attempts each forbidden change and asserts rejection under a unanimous witness vote.

### 4.11 Fork and migration ladders

**Fork 1, minimal consensus transition.** Variant authority and signature verification, PQ block and witness signing, PQ memos, fee and size limits, state anchor, wire gating, activation latch. Nothing else.

**Fork 2, optional protection.** Protected profile, owner-change delay, recovery commitments, vault accounts, light profile. Gated on the formal models and its own vote.

**Fork 3, governance-gated enforcement.** Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable. Each on its own vote.

The migration ladder:

- At activation, wallets publish a PQ memo key on first unlock and prefer PQ memos wherever the recipient has one.
- At activation plus six months, the first transaction an account sends carries a PQ authority added in the same transaction, bundled by the wallet. Nothing is blocked and nothing is lost.
- At activation plus six months, a classical-only authority can no longer be the recipient of a transfer. Senders see it before signing, when a human is present.
- At deadline D, no earlier than activation plus two years, classical-only authorities stop authorizing. Balances are untouched; the account is frozen, not forfeited.
- Witnesses deschedule earlier. A witness without a PQ signing key stops being scheduled at activation plus six months.
- Recovery MUST NOT rest on classical proof of possession. The deadline binds whether or not the owner acted. Post-deadline recovery evidence must be unrelated to the broken scheme.

### 4.12 Authority classes and Gate G2

Every authority is classified as one of:

| Class | Definition | Changes the security property |
|---|---|---|
| `classical-only` | No PQ keys, classical keys alone reach threshold | No |
| `mixed` | PQ keys exist, classical keys alone reach threshold | No |
| `pq-only` | PQ keys alone reach threshold | Yes |
| `and-hybrid` | Neither family alone reaches threshold, and the sum does, so at least one hybrid signature is required | Yes |

The earlier draft listed a fifth class, `pq-capable`, defined as "PQ keys exist but do not reach threshold alone". That definition is identical to `mixed` whenever classical keys reach threshold, and identical to `and-hybrid` when they do not. It carried no distinct state, so it is removed rather than left to make the dashboard double-count.

Gate G2(a) counts only `pq-only` and `and-hybrid`. Value in `mixed` authorities counts as unmigrated. The migration dashboard reports all four classes separately.

### 4.13 Assurance and conformance

- Two independent verifiers for every consensus PQ algorithm. The primary is a vendored pinned C implementation. The second is OpenSSL 3.5 or AWS-LC, statically linked and pinned. Two builds of the same codebase do not satisfy the requirement.
- `fc::pq::verifier_disagreement_count()` is exported. A non-zero value logs at error level, appears in the database API and node health output, and is documented as an incident.
- Fault injection proves a disagreement is detected, not silently accepted.
- `sigGen` reproduces NIST outputs byte for byte in deterministic and hedged modes.
- The conformance suite includes tampered verification vectors: modified message, modified `z`, modified commitment, modified hint.
- FIPS 203 section 7.3 implicit rejection is covered: a malformed ciphertext yields a pseudorandom secret, not an error.
- Every shipped parameter set is covered. A set that is built but uncovered is not shipped.
- Benchmarks use an optimized build and an optimized classical baseline. The published table states core count and slot fraction.
- The performance text states measured per-operation ratios and the aggregate block-validation figure. It does not claim PQ verification is faster than ECDSA.
- Sustained-load measurement on a real network remains open and is labeled open.

### 4.14 API and client contracts

- No published RPC or wallet method changes arity. A trailing C++ default does nothing over RPC.
- New capability uses new names, following `create_witness_pq` and `update_witness_pq`.
- PQ-aware discovery methods exist: `get_required_signatures_pq`, `get_potential_signatures_pq`, and `verify_account_authority` accepting PQ keys.
- `get_required_fees` and every size-priced operation compute fees under the chain's format on the API thread.
- `broadcast_transaction_with_callback` registers under the id the chain will compute.
- The client libraries expose `getAnchorStatus()`, `getProtectionStatus()` and `getSchemeStatus()`.
- The client libraries serialize fee schedules and `proposal_create` correctly, and can build, sign, submit, approve and execute a committee parameter change end to end.
- The wallet weight accumulator uses a 64-bit sum. A sum above 65535 must not wrap.
- Importing an account's own PQ memo key reports it as the account's own, matching classical `import_key` behavior.

### 4.15 Security target

The published security-target section states what the design does not protect:

- Historical memos are eventually public. SNDL cannot be undone.
- A stolen active key can spend liquid funds unless they are held under a protected profile or vault.
- A single broken hash family is survivable only where family separation was actually applied.
- Governance can still change fees and limits within the invariant floor.
- Pure-JS PQ signing is not constant-time and is limited to verification and low-value hot wallets.
- Hardware security modules and hardware wallets have a PQ firmware gap.
- A hybrid signature is only as independent as its key derivation. The independent-entropy option exists for that reason.

When a security claim is narrowed, the prior claim is quoted and marked superseded. Silent edits are prohibited.

---

## 5. Unified work package index

Branch names use the `pqr` prefix to avoid collision with the already-merged `pq*` branches. Each package maps to one repository and one feature branch.

| WP | Branch | Repo | Priority | Depends on | Source |
|---|---|---|---|---|---|
| R0 | `core/pqr0-ct-ecdh` | fc | P0 pre-fork | none | A0 |
| R1 | `fc/pqr1-upstream-first` | fc | P0 first | none | B0 |
| R2 | `fc/pqr2-canonical-parse` | fc | P0 | R1 | A1, B5, B12 |
| R3 | `core/pqr3-gated-wire` | core | P0 | R1, R2 | B1, D0-D2 |
| R4 | `core/pqr4-format-invariants` | core | P0 | R3 | B2 |
| R5 | `core/pqr5-serve-fidelity` | core | P0 | R3, R4 | B3 |
| R6 | `core/pqr6-activation` | core | P0 | R3, R4 | B4, A10 |
| R7 | `fc/pqr7-dual-verifier` | fc | P0 | R2 | A2, B12 |
| R8 | `core/pqr8-pq-verification` | core | P0 | R3, R7 | B5, B6, B7, A13, D3-D5 |
| R9 | `core/pqr9-authority-classes` | core | P0 | R8 | B7 |
| R10 | `core/pqr10-state-anchor` | core | P0 | R3, R4 | A4 |
| R11 | `core/pqr11-memo-p2p` | core, net | P0 | R3, R7 | B11, A0, D6, D12 |
| R12 | `core/pqr12-address-auths` | core | P0 | R8 | B9, D8 |
| R13 | `core/pqr13-api-compat` | core | P0 | R8 | B10 |
| R14 | `core/pqr14-governance-invariants` | core | P0 | R6 | A7 |
| R15 | `core/pqr15-migration-ladder` | core | P1 | R8, R9 | B8 |
| R16 | `core/pqr16-protected-profile` | core | P1 | R15, R18 | A8 |
| R17 | `core/pqr17-canary` | core | P0 parallel | R3 | A5 |
| R18 | `x/pqr18-formal-models` | core | P0 parallel | none | A9 |
| R19 | `x/pqr19-assurance` | all | P0 parallel | none | A3, B14, B15 |
| R20 | `x/pqr20-citation-security-target` | all | P0 parallel | none | A12, A14 |
| R21 | `fc/pqr21-kdf-floors` | fc, js, py | P0 parallel | none | A11 |
| R22 | `core/pqr22-hash-families` | fc, core | P0 | R2 | A6 |
| R23 | `x/pqr23-replay-doctrine` | core | P0 ship gate | R3, R4, R5 | B13 |
| RJ | `js/pqr-client-fidelity` | bitshares-js | P0 | R3, R8 | A1 J6, A2 J7 |
| RP | `py/pqr-client-fidelity` | python-bitshares | P0 | R3, R8 | A1 P5, A2 P6 |
| RD | `x/pqr-bsip-package` | workspace | P0 parallel | none | A1, A2, base Appendix C |

Client packages do not wait on a foreign merge. They consume shared fixtures through `x/interop-matrix`.

---

## 6. Acceptance index

Each gate is evidence-based. A gate is not satisfied by a code review alone.

| ID | Gate |
|---|---|
| AX-R0 | 500 random key pairs plus a fixed vector produce byte-identical ECDH output; the timing test distinguishes the constant-time path from the variable-time reference; the fix ships as a point release on the legacy line. |
| AX-R1 | A clean clone builds with no local submodule override; the submodule pin is reachable from an upstream branch; a deliberately unpublished pin fails CI. |
| AX-R2 | Every negative vector is rejected with a distinct error; one million fuzz iterations are clean under ASan and UBSan; every accepted encoding re-serializes byte-identically. |
| AX-R3 | For every gated structure, `pack_legacy(object_with_pq_data) == pack_legacy(object_without_pq_data)` byte for byte; the append-only diff check passes; operation tags 0 through 79 match the checked-in table. |
| AX-R4 | A receiving node records the same block id as the producer; a chain that activates mid-run stays joinable; the audit table of caches, thread boundaries and format capture sites is committed. |
| AX-R5 | The activation-window test passes: blocks produced after the hardfork time but before the parameter is set serve byte-identically via `get_item` and P2P. |
| AX-R6 | Two binaries built with different override dates either interoperate or fail with the explicit format-fingerprint diagnostic; a proposal clearing a latched parameter is rejected. |
| AX-R7 | All ACVP known-answer tests pass on both verifiers; fault tests detect every injected fault; the disagreement counter is reachable and alerting. |
| AX-R8 | A PQ-only account transfers with zero classical signatures; a hybrid signature with a missing or wrong PQ leg is rejected; an over-length, under-length, wrong-algorithm or duplicate signature is rejected before verification; a small body with 10,000 declared signatures is rejected cheaply. |
| AX-R9 | A classically signed block from a PQ-registered witness is rejected; the dashboard classes sum to total value; a synthetic chain where every account is `mixed` reports 0% migrated. |
| AX-R10 | Two independent serializers agree on `state_hash` for a mainnet snapshot; a corrupted state is rejected; a node syncing from a snapshot plus anchor reaches the same head as a full-replay node. |
| AX-R11 | PQ memo encryption failure produces an error, never a classical memo; a legacy recipient derives a byte-identical AES key; both peers derive the same P2P key; a foreign implementation recovers the plaintext from the emitted vector alone; a PQ node and a legacy node stay peered. |
| AX-R12 | An account with a current address authority is refused by the PQ-only path; the address migration preserves weights and thresholds; the refusal fires on a real account fixture; a co-signer warning is tested. |
| AX-R13 | Every pre-existing RPC and wallet method signature is unchanged; a size-priced operation quoted by the API is accepted by the chain; synchronous broadcast returns; a third-party-shaped client discovers required PQ keys. |
| AX-R14 | Every forbidden parameter change is rejected on a private chain under a unanimous witness vote; permitted agility changes still succeed. |
| AX-R15 | Each ladder step rejects exactly what it should; the deadline parameter is settable years ahead and visible to wallets; a classical-only recipient is refused with a pre-signing message; an unscheduled witness produces no blocks; post-deadline recovery accepts no classical signature evidence. |
| AX-R16 | Every property in AX-R18 holds; a stolen owner key cannot complete a takeover during the delay; a stolen recovery key can only freeze; a misconfigured guardian set cannot permanently lock an account without a published exit path. |
| AX-R17 | The canary is reproduced independently in JS and Python from the published seed; a testnet claim triggers the emergency path; the sunset drill executes end to end. |
| AX-R18 | The Python model checker and TLC agree on distinct-state count for every configuration; all properties hold; CI is red if either checker disagrees; no protected-profile or commitment-reveal merge without this gate. |
| AX-R19 | The two-human gate is enforced by branch protection; nightly KATs, sanitizers, fuzzing, dudect spot checks, fault tests, dual-verifier agreement and replay are green for seven consecutive days; reproducible builds match; zeroization test passes. |
| AX-R20 | Every BSIP citation traces to a dated primary source in `references.json`; the IR 8547 status conflict is resolved in writing; the security-target and retraction section is published and human-reviewed. |
| AX-R21 | Floors and entropy are enforced in core, JS and Python; identical inputs produce identical seeds across all three; weak-password rejection is tested. |
| AX-R22 | Family separation is asserted in code and tested; recovery commitment vectors cover both families; no consensus path is reachable with SHA-1. |
| AX-R23 | Recorded-id replay is green on a real block log; the activation-window test is green; the full suite is green; the coverage-limitation statement is committed. |
| AX-RJ | A committee parameter change executes end to end from bitshares-js; byte-identical serialization against the shared corpus; the canary is reproduced; the new contract surfaces render against fixture API responses. |
| AX-RP | A committee parameter change executes end to end from python-bitshares; the wallet and chain agree on authority satisfaction above 65535 and for account and address authorities; byte-identical serialization against the shared corpus. |
| AX-RD | BSIPs 137 through 152 carry the merged positions, vectors and acceptance criteria. |

---

## 7. Delta against the base specification

| Base section | Amendment |
|---|---|
| 1 Executive mandate | Add the security-target and retraction discipline (R20). Add the rule that hardening never delays the ECDSA exit (R6). Add the format and protection invariants. |
| 2.1 Guidance baseline | Reconcile every citation against a dated primary source (R20). Do not assert IR 8547 final status until verified. |
| 2.2 Inventory | Add the legacy ECDH timing leak (R0). Add `address_auths` (R12). Add API-thread format capture, fee misquotation, broadcast-callback id divergence, and the current build's wire defects (R4, R13). |
| 3.1 Algorithm selection | One primary KDF, HKDF-SHA-384. Add hash-family separation (R22). |
| 3.2 S-1 | `public_key_type` stays the 33-byte legacy type. PQ keys use `pq_public_key_type` and `authority.pq_key_auths` (R3, R8). |
| 3.2 S-2 | `signature_type` stays the 65-byte compact signature. PQ signatures use `signed_transaction.pq_signatures` and a key-reference envelope (R3, R8). |
| 3.2 S-3 | The version field is removed. Format selection uses `pq_format` and `pq_gated`, with zero-byte legacy emission. Hand-written packers are used only where reflection cannot express the layout (R3). |
| 3.2 S-4 | New-era identifier floor is 256 bits. RIPEMD-160 is legacy-only (R22). |
| 3.2 S-5 | `memo_data` keeps its legacy fields. PQ ciphertext is a gated field. Fail closed. Sender-read asymmetry is documented (R11). |
| 3.3 Authorities | Mixed authorities are valid during transition but classified as `mixed` and count as unmigrated. Add the four classes (R9). |
| 3.4 Signature semantics | A hybrid signature requires both legs. A mixed authority is not protection. Add the alongside-is-not-protection theorem (R8, R9). |
| 4.1 Performance | Replace "comparable to or faster than ECDSA" with measured per-operation ratios plus the aggregate block-validation figure. Add client-side signing cost (R7). |
| 4.2 Size limits | `maximum_block_size` is the throughput knob. Add exact-length checks, count caps, a dedicated signature budget, and cheap-checks-first ordering (R8, R13). |
| 7.1 P2P | Bidirectional KEM, canonically ordered. Single-direction text is a defect (R11). |
| 7.2 Wallets | Add tiered Argon2id, 80-bit entropy, account-bound salt, zeroization, independent entropy, and the single-seed risk statement (R21). |
| 8.3 FIPS posture | Consensus verification requires two independent implementations, pinned and statically linked, with disagreement telemetry (R7). |
| 9.1 Branch topology | Add the two-human review gate and the adversarial review log (R19). |
| 9.2 Repository staging | fc is a first-class upstream-first track. No personal-fork pins. No green claims against unpublished submodules (R1). |
| 10.1 Phases | Two-phase activation with a latched committee parameter. The fork ladder is the release plan, not the activation mechanism (R6). |
| 10.2 Gates | Gate G1 adds R0, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R17, R18, R19, R20, R21, R22, R23. Gate G2 counts only `pq-only` and `and-hybrid` (R9). |
| 10.2 Recovery | Recovery must not rest on classical proof of possession. The deadline binds regardless of adoption (R15). |
| 11 Risk register | Add format capture, history incompatibility, API arity break, build-date divergence, governance-tooling incapacity, algorithm downgrade by length match, PQ verification bypass, address authorities, unbounded allocation, and single-seed compromise. |
| 11.1 Agility rules | Agility is bounded by consensus-enforced invariants (R14). |
| 13 Library contracts | Add required-PQ-key discovery, authority class, activation and latch status, deadline, governance-path capability, anchor status, protection status and scheme status (RJ, RP). |
| Appendix A | AX-3 is strengthened to recorded-id reproduction plus the activation-window test plus a full-suite requirement (R23). |
| Appendix B | Merge order is replaced by Section 12. |
| Appendix C | BSIP package is extended by Section 11. |
| Appendix E | Citations are reconciled in R20. |

---

## 8. Merge order

Pre-fork and independent:

1. R0 ships alone on the legacy line as a point release.
2. R19, R20 and R18 start in week one in parallel.

Foundation, in order:

1. R1, upstream-first fc.
2. R2, canonical parse.
3. R3, gated wire.
4. R4, format invariants.
5. R5, serve fidelity.
6. R6, activation.

Consensus verification, in order:

1. R7, dual verifier.
2. R8, PQ verification.
3. R9, authority classes.
4. R12, address authorities.
5. R13, API compatibility.
6. R11, memos and P2P.
7. R10, state anchor.
8. R14, governance invariants.
9. R17, canary.
10. R22, hash families.
11. R23, replay doctrine.

Fork 1 gate: R0, R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R17, R18, R19, R20, R21, R22, R23, RJ, RP, plus every existing Gate G1 condition.

Fork 2: R15 and R16, gated on R18 and their own votes.

Fork 3: sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable, each on its own vote.

Client branches stack on the existing JS and Python branches and consume shared fixtures through `x/interop-matrix`. No client branch waits on a foreign merge.

---

## 9. Fork 1 gate conditions

Fork 1 activates only when all of these are true:

- R0 is shipped on the legacy line.
- The fc track is upstream-first and the pin is published.
- Legacy wire bytes are byte-identical for every gated structure, including when the in-memory object holds PQ data.
- The activation-window test passes.
- A PQ-only account transfers with zero classical signatures.
- A classically signed block from a PQ-registered witness is rejected.
- The state anchor is computed by two independent serializers and agrees.
- The canary is reproduced in three languages.
- The governance invariants reject every forbidden change.
- Recorded-id replay is green on a real block log.
- The full suite is green, not only the targeted tests.
- The two-human review gate is enforced.
- Every citation is reconciled.
- Every client can execute a committee parameter change end to end.
- Every existing Gate G1 condition from the base specification still holds.

If any condition fails, Fork 1 slips. Hardening work never delays the exit from secp256k1, but the exit never ships on an unverified wire format.

---

## 10. Explicit rejects

| Position | Source | Rejected because |
|---|---|---|
| ML-DSA-65 and ML-KEM-768 as the target | PR #2869 as built | Non-CNSA. The PR's cost figures are a lower bound, not this program's budget. |
| Mandatory dual-family ML-DSA and SLH-DSA for every value-bearing authority | pi314x | 7.8 kB to 29.8 kB hash-based signatures per authority destroys block-space economics at 2 MB blocks. Retained as an opt-in tier. |
| SLH-DSA in the default consensus path | pi314x | Non-CNSA. Opt-in escape hatch only. |
| Embedded public keys in every signature | PR #2869 as built | Pays for the key twice and costs about 35% of throughput. Full-key mode uses a key reference. Full embedding only in commitment mode. |
| A version field on `signed_transaction`, `signed_block`, or any genesis-era structure | Base spec S-3 | It changes the encoding of structures that have existed since genesis. The PR already paid for this with an unjoinable chain. Gated zero-byte fields replace it. |
| Single-direction ML-KEM in the P2P handshake | Base spec 7.1 | ML-KEM is not commutative. The two peers derive different keys. |
| Recovery by classical proof of possession | Base spec BSIP-144 | After the break, possession of the classical key identifies everyone. The PR's own migration document refutes it. |
| P2P off by default with no negotiation | PR #2869 as built | It isolates the node. The 5000-5099 negotiation range and transcript-signed downgrade protection are retained. |
| "Hashing needs no action" | PR #2869 surface table | It ignores RIPEMD-160 and hash160 HTLC preimages at about 2^80 under Grover. The base spec's HTLC analysis stands. |
| 33-byte commitments as the default authority representation | pi314x | Reveal races are a new bug class. Full keys remain the default; commitments are opt-in with model-checked invariants. |
| HKDF-SHA-512 as the primary combiner KDF | pi314x | CNSA alignment favors SHA-384. One primary KDF. |
| SP 800-208 excluded outright | pi314x | The state-reuse objection applies to account keys and backup-restorable signers, not HSM-counter release signing. LMS is retained for releases. |
| Recovery commitments mandatory for all new accounts | pi314x | UX and adoption cost. SHOULD for ordinary accounts, MUST for protected, witness and institutional accounts. |
| Personal-fork submodule pins | PR #2869 as built | A core branch may not claim green tests against an unpublished submodule. |
| Tuning test expectations to reach green | PR #2869 review record | Recomputing budgets and pay is domain work. Adjusting numbers until the suite passes masks regressions. |
| Adding a C++ default argument and calling it an API-compatible change | PR #2869 review record | The wallet API applies no default arguments over RPC. Existing callers fail with "too few arguments passed to method". |
| Non-English comments in changed files | PR #2869 review record | The repository is English-only. |

---

## 11. BSIP package

Existing BSIPs are amended. New BSIPs are added.

| BSIP | Title | Change |
|---|---|---|
| 137 | Variant public key and signature types | Rewrite for gated fields: legacy `public_key_type` unchanged; `pq_public_key_type`, `pq_signature_type`, `authority.pq_key_auths`, `signed_transaction.pq_signatures`. |
| 138 | PQ key derivation from brainkeys | Add tiered Argon2id, 80-bit entropy, account-bound salt, independent-entropy path, and the single-seed risk statement. |
| 139 | PQ memo format | Add fail-closed rule, sender-read asymmetry, activation-aware path, bidirectional P2P combiner, and the HKDF-SHA-384 decision record. |
| 140 | No-fork PQ key registry | Unchanged from the base specification. |
| 141 | Confidential operations deprecation | Unchanged from the base specification. |
| 142 | Fee schedule, size limits, signature-byte budget | Add exact-length checks, count caps, dedicated PQ signature budget, and measured performance table. |
| 143 | HTLC hash set and `balance_claim` sunset | Unchanged. The RIPEMD-160 analysis stands. |
| 144 | Legacy sunset, freeze and recovery | Redefine the Gate G2 metric; add the migration ladder; remove classical proof of possession from recovery; add the witness deadline. |
| 145 | Canonical state hash and post-quantum history anchor | New. |
| 146 | Dual-implementation consensus verification and disagreement telemetry | New. |
| 147 | Canonical PQ encoding rules and hybrid no-downgrade rule | New. |
| 148 | Governance-bounded crypto-agility and consensus invariants | New. |
| 149 | ECDSA canary and emergency sunset path | New. |
| 150 | Protected account profile: delays, recovery, contest, guardians, vaults, light profile | New. |
| 151 | Hash-family separation and new-era identifier floor | New. |
| 152 | Commitment-mode reveal window | New. |
| 153 | API compatibility and PQ-aware discovery | New. |

Numbers are placeholders. The content mapping carries if the real numbers differ at submission.

---

## 12. Risk register additions

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Format-dependent value captured under the wrong format | High if unguarded | Severe, chain split | Format-tagged caches, explicit thread boundaries, recorded-id replay, activation-window test. |
| Historical block or transaction cannot be read | High with in-place type conversion | Severe, unjoinable chain | Gated fields, hand-written packers, legacy byte-identity tests, real block-log replay. |
| PQ verification bypassed because only the classical leg is checked | High in the current build | Severe, false security | PQ-only authority test, hybrid both-leg test, negative tests. |
| Algorithm downgrade by length match | Medium | High | Per-surface pinned algorithm table, exact lengths, reject wrong family. |
| API arity break | High if defaults are used | High, exchange outage | New method names, arity diff test, governance path end to end. |
| Build-date divergence | Medium | High, chain split | On-chain activation state, format fingerprint, explicit diagnostic. |
| Governance tooling cannot pass a parameter change | Medium | High, activation blocked | Fee-schedule serialization and proposal correctness in both clients. |
| Address authority left spendable | Medium | High, false migration | Inventory, current-state refusal, separate migration command, co-signer warning. |
| Unbounded allocation on PQ decode | Medium | High, remote DoS | Exact size before allocation, canonical varints, fuzz corpus. |
| Single-seed compromise loses both families | Medium | High | Independent-entropy path, documented residual risk, hardware-backed option. |
| JS side channel | Medium | Medium | Verification-only policy for pure JS, WASM or native signing for high value, independent audit. |
| HSM and hardware-wallet PQ gap | Certain near term | Medium | Custodian guidance, honest documentation, vendor tracking. |

---

## 13. Review protocol

The build is presented to Qwen 4 and GLM 5.4 in this order:

1. This specification.
2. The implementation plan.
3. The evidence bundle: wire-compat vectors, replay report, conformance report, formal-model output, dual-verifier disagreement log, benchmark table, citation file.
4. A diff against the base specification and against the two originals.

Every review finding is recorded in `POST_QUANTUM_REVIEWS.md` with:

- the claim challenged,
- the finding,
- the resulting change or explicit rejection,
- the reviewer model string,
- the commit that resolves it.

An over-promise is retracted in writing. The prior text is quoted and marked superseded. Silent edits are prohibited.

The two named human reviewers sign the final Fork 1 gate. Agent review does not substitute for that signature.

---

## 14. Provenance and open questions

### 14.1 Provenance

- `Comparison Spec vs Pi314.md` and `Comparison Spec vs Core Pull 2869.md` are retained unaltered.
- A1 mechanisms are attributed to pi314x/bitshares-core and pi314x/bitshares-fc, branch `post-quantum-migration-plan`.
- A2 mechanisms are attributed to bitshares-core PR #2869, head `91817582955ed6aa414742b549ee55180fe77cd9`, and the xiao93 review of 18 November 2026.
- The current-build defects in Section 3 are attributed to this repository at the stated commit.

### 14.2 Open questions for the review

1. Is IR 8547 final or still an initial public draft? R20 resolves it against a dated primary source.
2. Which second verifier is available for ML-KEM-1024 under the pinned OpenSSL 3.5 build? If OpenSSL lacks it, AWS-LC or liboqs is the second verifier, and the independence matrix records the pairing.
3. Resolved during planning. Reflection plus an appended `pq_gated` field covers every genesis-era structure that needs one, including the witness operations, because `GRAPHENE_EXTERNAL_SERIALIZATION` only instantiates the reflected packer and does not enumerate fields by hand. A hand-written packer is needed only for a structure whose field order must differ between formats, and no such structure has been found in the current tree. R3 records the audit result in the branch README.
4. What is the exact fee and size impact of the key-reference envelope at 2 MB blocks? R7 and R13 produce the measured table.
5. Can the existing `chain_test` suite be restored without changing test expectations? R0 answers this before any consensus change.
6. Does the current Python and JS serializer already break legacy public-key bytes, or only the new PQ paths? RJ and RP answer this with the shared negative corpus.

---

## 15. Definition of done for this specification

This specification is done when:

- every A1 and A2 adoption has a home in the unified package index,
- every conflict between A1 and A2 has an adjudication,
- every current-build defect has an owning package,
- every package has an acceptance gate,
- every rejected position has a reason,
- the fork gate is stated as a checklist,
- the review protocol names the evidence bundle.

The implementation plan in `docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md` carries the ordered tasks. The plan is subordinate to this specification. If a task and this specification disagree, this specification wins.
