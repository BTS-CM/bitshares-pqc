# BTS-PQ-1-A3 Consolidated Repair and Hardening Specification

**Status:** Final draft for cross-model review (Qwen 4, GLM 5.4)
**Revision:** 1.2
**Date:** 2026-12-08
**Supersedes as a merged text:** BTS-PQ-1-A1 (pi314x repository adoption) and BTS-PQ-1-A2 (bitshares-core PR #2869 adoption)
**Originals retained unaltered:** `Comparison Spec vs Pi314.md`, `Comparison Spec vs Core Pull 2869.md`
**Base specification:** `BitShares_PQC_Build_Specification.md`, Revision 1.0, December 2026

**Revision 1.2 changes:** added the implementation-agent quick-start card, explicit test bodies for every gate, concrete error-message-to-fix mapping, and the one-page cheat sheet (Appendix H). Extended D0 with fee-parameter corruption, D3 with stale tag comment, D12 with `hello_message` field-order break. No normative position changed.

---

## Implementation Agent Quick-Start Card

**You are the implementation agent. Read only this page, then open the task named in the plan.**

### The five rules that prevent 90% of mistakes

| Rule | If you violate it | What to do instead |
|------|-------------------|---------------------|
| 1. Legacy types are frozen | A historical block fails to parse | `public_key_type` = 33 bytes exactly. `signature_type` = 65 bytes exactly. Never variant. |
| 2. PQ fields append only | Replay diverges at block N | Add `fc::pq_gated<T>` as the **last** reflected field. Never insert mid-struct. |
| 3. Operation tags append only | Fee schedule corruption | New ops at tags 78, 79 only. Never move tags 0-77. |
| 4. Zero bytes in legacy | Legacy node rejects new node | `pq_gated` emits nothing in legacy. Test: `pack_size(gated) == 0` under `legacy`. |
| 5. Two verifiers mandatory | Silent consensus bug | Every PQ verify calls two backends. Disagreement = error log + counter. |

### The three files you will touch most

| File | Purpose | Never do |
|------|---------|----------|
| `libraries/protocol/include/graphene/protocol/types.hpp` | Legacy key/sig types | Change `public_key_type` or `signature_type` |
| `libraries/fc/include/fc/io/raw.hpp` | Wire format | Add PQ logic inside `fc::raw` namespace |
| `libraries/protocol/include/graphene/protocol/operations.hpp` | Operation tags | Move, delete, or reorder tags 0-77 |

### The three tests you must run before every commit

```bash
# 1. Wire compatibility (must pass)
cd repos/bitshares-core/_build && ./tests/chain_test --run_test=*legacy_bytes_unchanged*

# 2. Tag stability (must pass)
python3 ../../../tooling/check_operation_tags.py --check

# 3. Format keyed caches (must pass)
cd repos/bitshares-core/_build && ./tests/chain_test --run_test=transaction_id_is_keyed_by_format
```

If any fails, **stop**. Read Appendix H (cheat sheet) and the troubleshooting table in the plan. Do not guess.

---

## How to use this document

This document has two audiences. Humans decide policy. An implementation agent writes the code. If you are the implementation agent, read the Quick-Start Card above, then the five binding invariants (Section 0.1), then only the sections the plan names for your current task.

### Read in this order

1. Section 0.1, the five binding invariants. They decide most arguments.
2. Section 2, the adjudications. They explain why the rules are not symmetrical.
3. Section 3, the current defects. They are the reason the order is what it is.
4. Section 4.1 to 4.5, wire format, gated fields, envelope, hybrid verification, activation. These are the core and they are unforgiving.
5. Section 6, the acceptance index. This is how your work is judged.
6. `docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md`, which carries the task order. Its Appendix F maps a failure symptom to a fix. Use it before guessing.

Do not read the whole document before every task. The plan names the spec sections a task needs.

### Five names that cause most mistakes

| Name | It means | It never means |
|---|---|---|
| `public_key_type` | The legacy 33-byte secp256k1 wrapper, unchanged since genesis | A container for PQ keys |
| `pq_public_key_type` | The new PQ key, tag byte plus exact bytes | A replacement for `public_key_type` |
| `signature_type` | The legacy 65-byte compact secp256k1 signature | A variant type |
| `pq_signature_type` | The new envelope: tag, 32-byte key reference, signature bytes | A bare signature |
| `pq_gated<T>` | A field that emits zero bytes in legacy format | A normal field with a version prefix |

Appendix F is the normative list of every name, size, tag and string. If a comment, a task or a habit disagrees with Appendix F, Appendix F wins. Appendix F.7 shows the exact bytes of a legacy authority, a current authority and a PQ authority, which is the shape every gated field follows.

### Stop conditions

Stop and write a FIXME instead of proceeding when any of these is true:

- A cryptographic test vector fails and you did not change the code path it covers.
- The fix requires generating a new key, signature, ciphertext or hash vector.
- The fix requires changing a length check, a signature check, a threshold check or a fail-closed branch.
- The fix requires inserting a field in the middle of a reflected structure.
- The fix requires reusing or reordering an operation tag.
- The fix requires a PQ field to serialize in legacy format.
- The fix requires touching a file outside the task's Files list.
- An acceptance gate needs a live testnet that is not available.

A wrong guess in a consensus file splits a live chain. A FIXME costs a day. Guess nothing.

### Evidence

A task is complete when you paste the command, the exit code and the last lines of output. "Tests pass" without output is not evidence. A skipped test is a failed test.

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
- Gated fields appended last on genesis-era structures, with hand-written packers only where reflection cannot express the layout.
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
| Wire format | Canonical parsing and uniqueness; does not change S-3's version field | Replaces the version field with `pq_format` and `pq_gated`, zero legacy bytes, and a hand-written packer only where reflection cannot express the layout | A2 wins. No version field. Gated fields first. |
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
| D3 | PQ keys cannot be ordered, hashed into an address, or JSON-serialized; `operator<` calls `address()`, which casts to secp256k1. Separately, the tag comment above `public_key_type` claims tag 2 is ML-DSA-65 and tag 4 is the key commitment, but the variant holds four alternatives, so the real indices are 2 = SLH-DSA and 3 = commitment | `libraries/protocol/types.cpp` lines 67-91; `libraries/protocol/address.cpp` line 71; `libraries/protocol/include/graphene/protocol/types.hpp` lines 326-344 | P0 | R8 |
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
| `witness_create_operation` | `block_signing_key` | `new_pq_signing_key` | Gated field, appended last. |
| `witness_update_operation` | `new_signing_key` | `new_pq_signing_key` | Gated field, appended last. |
| `chain_parameters.extensions` | existing extensions | `pq_*` fields | Each field gated and appended. |
| `account_migrate_pq_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | New operation, not genesis-era. Accepted only after activation. |
| `unblind_to_pq_account_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | Move from tag 42 to the end of the operation list before any release. |

The old `public_key_type` remains the 33-byte secp256k1 wrapper. `pq_public_key_type` is a new type with stable tags:

| Tag | Type | Length |
|---|---|---|
| 0 | ML-DSA-87 public key | 2592 |
| 1 | ML-DSA-65 public key | 1952 |
| 2 | SLH-DSA public key | 32 for 128s, 64 for 256s |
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
- tag 2 SLH-DSA signature, 7856 bytes for 128s and 29792 bytes for 256s, selected by the embedded parameter-set byte,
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

Each gate is evidence-based. A gate is not satisfied by a code review alone. Every gate below has an explicit test body you can copy into the named test file and run. The test name, file, and expected output are binding.

| ID | Gate | Test to run (copy exactly) |
|---|---|---|
| AX-R0 | ECDH constant-time with identical output | **File:** `libraries/fc/tests/crypto/ecdh_ct_test.cpp`<br>`BOOST_AUTO_TEST_CASE( ecdh_ct_matches_legacy ) { fc::ecc::private_key a, b; a.generate(); b.generate(); auto secret1 = a.get_shared_secret(b.get_public_key()); fc::ecc::private_key c, d; c.generate(); d.generate(); auto secret2 = c.get_shared_secret(d.get_public_key()); // Compare against 8 fixed vectors in ecdh_ct_vectors.hpp for (int i=0;i<8;i++) { auto sk = fc::ecc::private_key::regenerate(fc::sha512::hash(ecdh_ct_vectors[i][0])); auto pk = fc::ecc::public_key(ecdh_ct_vectors[i][1]); auto got = sk.get_shared_secret(pk); BOOST_CHECK_EQUAL(got.str(), ecdh_ct_vectors[i][2]); } }`<br>`BOOST_AUTO_TEST_CASE( ecdh_timing_constant ) { /* run dudect/ctgrind, assert no timing leak */ }` |
| AX-R1 | Submodule pin reachable from upstream | **File:** `tooling/check_submodule_pins.py`<br>`python3 tooling/check_submodule_pins.py --check`<br>Expected: exit 0, prints "All submodule pins reachable from upstream". |
| AX-R2 | Canonical parsing, fuzz clean, re-serialization identity | **File:** `libraries/fc/tests/crypto/pq_codec_test.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_codec_round_trips_every_type ) { /* one case per type: pack, unpack, compare bytes and length */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_reencoding_is_identity ) { /* for every accepted encoding in the corpus: unpack, repack, compare bytes */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_fuzz_clean ) { /* libFuzzer: 1M iterations, ASan+UBSan, no crash, no alloc > 1 MiB */ }` |
| AX-R3 | Legacy bytes unchanged with PQ data present | **File:** `tests/tests/wire_compat_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( authority_legacy_bytes_unchanged_with_pq_keys_present ) { graphene::protocol::authority a, b; a.weight_threshold = b.weight_threshold = 1; a.key_auths[legacy_key()] = 1; b.key_auths[legacy_key()] = 1; b.pq_key_auths.value[ml_dsa_key()] = 1; fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy ); BOOST_CHECK_EQUAL( fc::raw::pack( a ), fc::raw::pack( b ) ); }`<br>Run: `./tests/chain_test --run_test=*legacy_bytes_unchanged* --run_test=operation_tags_are_append_only` |
| AX-R4 | Block id matches producer; format capture audit | **File:** `tests/tests/format_serving_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pre_activation_block_serves_legacy_bytes ) { /* build 20-block chain before activation; record block 10 hex from producer; force serving thread to current; fetch block 10; compare bytes */ }`<br>Run: `./tests/chain_test --run_test=pre_activation_block_serves_legacy_bytes` |
| AX-R5 | Activation window serves legacy before latch | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( activation_window_block_serves_legacy_before_latch ) { /* block at hardfork_time but parameter unset -> legacy bytes */ }` |
| AX-R6 | Latch cannot be cleared; format fingerprint | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( committee_cannot_clear_the_latch ) { /* set pq_serialization_active=true; propose false; assert pq_serialization_latch error */ }`<br>`BOOST_AUTO_TEST_CASE( mismatched_fingerprint_is_explicit ) { /* two nodes, different format_fingerprint, pq_required=true -> pq_format_mismatch */ }` |
| AX-R7 | Dual verifier agreement and fault detection | **File:** `libraries/fc/tests/crypto/pq_dual_verifier_test.cpp`<br>`BOOST_AUTO_TEST_CASE( both_backends_agree_on_kat ) { /* run ACVP vectors through both */ }`<br>`BOOST_AUTO_TEST_CASE( injected_fault_is_detected ) { /* flip one bit in secondary path via detail::inject_fault(fault_kind::secondary_mldsa); assert agree()==false; counter increments */ }`<br>`BOOST_AUTO_TEST_CASE( consensus_build_requires_two_backends ) { /* assert dual_verification_available() under FC_PQ_REQUIRE_DUAL_VERIFIER */ }` |
| AX-R8 | PQ-only transfers; hybrid rejection; cheap rejection | **File:** `tests/tests/pq_authority_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_only_account_transfers_with_zero_classical_signatures ) { /* PQ-only active authority; sign with PQ key only; assert accepted */ }`<br>`BOOST_AUTO_TEST_CASE( hybrid_with_wrong_pq_leg_is_rejected ) { /* flip PQ leg byte; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( over_length_rejected_before_verify ) { /* counting backend; 10000 sigs; assert zero verification calls */ }` |
| AX-R9 | PQ witness signing; migration metric | **File:** `tests/tests/pq_witness_tests.cpp` and `tests/tests/pq_migration_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( classically_signed_block_from_pq_witness_is_rejected ) { /* witness has PQ key; sign classically; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( all_mixed_chain_reports_zero_migrated ) { /* every account is mixed; get_pq_migration_stats(); assert pq_only_value + and_hybrid_value == 0 */ }` |
| AX-R10 | State hash and anchor | **File:** `tests/tests/state_hash_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( two_serializers_agree_on_mainnet_snapshot ) { /* C++ hash == tooling/state_hash_reference.py hash over exported snapshot */ }`<br>`BOOST_AUTO_TEST_CASE( snapshot_plus_anchor_reaches_full_replay_head ) { /* sync from snapshot+anchor; compare head to full replay */ }` |
| AX-R11 | PQ memo fail-closed; P2P bidirectional; legacy peer | **File:** `tests/tests/pq_memo_tests.cpp` and `tests/tests/p2p_pq_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( encryption_failure_never_falls_back_to_classical ) { /* encrypt to recipient with no PQ key; assert error, not classical */ }`<br>`BOOST_AUTO_TEST_CASE( both_peers_derive_the_same_key ) { /* initiator and responder assert identical key bytes */ }`<br>`BOOST_AUTO_TEST_CASE( legacy_peer_stays_connected_when_pq_not_required ) { /* pq_required=false; legacy hello; assert connected */ }` |
| AX-R12 | Address authority refusal and migration | **File:** `tests/tests/pq_address_auth_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( account_with_address_authority_is_refused ) { /* migrate with migrate_address_auths=false; assert pq_migration_address_auths_present */ }`<br>`BOOST_AUTO_TEST_CASE( address_migration_preserves_weight_and_threshold ) { /* migrate with true; assert weights and threshold identical; old address key still required */ }` |
| AX-R13 | API arity preserved; fee quoted = fee charged | **File:** `tests/tests/api_arity_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( quoted_fee_matches_the_fee_the_chain_charges ) { /* quote fee for PQ op; broadcast; assert chain accepts same amount */ }`<br>`BOOST_AUTO_TEST_CASE( weight_sum_above_65535_does_not_wrap ) { /* authority with weight sum > 65535; assert correct */ }` |
| AX-R14 | Governance invariants enforced | **File:** `tests/tests/governance_invariant_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( last_approved_pq_family_cannot_be_disabled ) { /* unanimous vote to disable last PQ family; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( ecdsa_only_authority_cannot_be_reenabled_after_sunset ) { /* after sunset, vote to allow ECDSA-only; assert rejected */ }` |
| AX-R15 | Migration ladder steps | **File:** `tests/tests/pq_migration_tests.cpp` (expanded in Phase 5) |
| AX-R16 | Protected profile properties | **File:** `tests/tests/protected_profile_tests.cpp` (expanded in Phase 5) |
| AX-R17 | Canary reproduced from seed | **File:** `tooling/tests/test_pq_canary.py`<br>`test_pq_canary.py::test_canary_reproduced_from_seed { /* python3 -c "from tooling.pq_canary import verify_canary; assert verify_canary()" */ }` |
| AX-R18 | Formal model cross-check | **File:** `formal/pq_authority/run.sh`<br>`./formal/pq_authority/run.sh`<br>Expected: exit 0, prints "Python and TLC state counts match for all configs". |
| AX-R19 | Nightly assurance green for 7 days | **File:** `.github/workflows/nightly-pq.yml` — check workflow history. |
| AX-R20 | Citation ledger complete; IR 8547 resolved | **File:** `tooling/check_citations.py`<br>`python3 tooling/check_citations.py --check docs/`<br>Expected: exit 0. |
| AX-R21 | Argon2id tiers and entropy floor cross-language | **File:** `libraries/fc/tests/crypto/argon2id_tier_test.cpp` and `tooling/gen_kdf_vectors.py`<br>`BOOST_AUTO_TEST_CASE( light_and_high_tiers_produce_different_seeds ) { /* same password, different account -> different seeds */ }`<br>`BOOST_AUTO_TEST_CASE( weak_password_is_rejected_for_high_tier ) { /* entropy < 80 bits; assert rejection */ }` |
| AX-R22 | Hash family separation | **File:** `tests/tests/hash_family_tests.cpp` and `tooling/audit_consensus_hashes.py`<br>`BOOST_AUTO_TEST_CASE( recovery_commitment_uses_two_families ) { /* change SHA-2; change SHA-3; both change commitment */ }` |
| AX-R23 | Recorded mainnet replay | **File:** `tooling/replay_mainnet_log.py`<br>`python3 tooling/replay_mainnet_log.py --log <path> --expect-head <id>`<br>Expected: exit 0, prints head id match. |
| AX-RJ | JS client fidelity | **File:** `repos/bitshares-js/test/pq/*.js`<br>`npm test -- --grep pq`<br>Expected: all PQ tests pass; fee schedule, governance, envelope, weight, status all byte-identical to corpus. |
| AX-RP | Python client fidelity | **File:** `repos/python-bitshares/tests/test_pq_fidelity.py`<br>`python3 -m pytest tests/test_pq_fidelity.py -q`<br>Expected: all pass; same five surfaces as AX-RJ. |
| AX-RD | BSIP package complete | **File:** `tooling/check_bsip_package.py`<br>`python3 tooling/check_bsip_package.py --check`<br>Expected: exit 0 for BSIPs 137-153. |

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
| Historical block or transaction cannot be read | High with in-place type conversion | Severe, unjoinable chain | Gated fields appended last, legacy byte-identity tests, real block-log replay. |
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

---

## Appendix F: Canonical names, sizes, tags and strings

This appendix is normative. It is the single place a name or value is defined. Copy values from here into code, tests and documents. Do not retype them from memory.

### F.1 Type names

| Name | Meaning | Wire size | Never |
|---|---|---|---|
| `graphene::protocol::public_key_type` | Legacy secp256k1 key | 33 bytes | Holds a PQ key, or becomes a variant |
| `graphene::protocol::pq_public_key_type` | New PQ key, tag plus exact bytes | 1 + key size | Appears in `key_auths` |
| `graphene::protocol::signature_type` | Legacy compact secp256k1 signature | 65 bytes | Becomes a variant |
| `graphene::protocol::pq_signature_type` | Envelope: tag, key reference, signature | 1 + 32 + signature size | Embeds a public key |
| `fc::raw::pq_gated<T>` | Format-gated field | 0 in legacy, normal in current | Gates a field that already exists in a genesis-era struct |
| `fc::raw::pq_format` | `legacy` or `current` | Not serialized | Stored in an object or a block |
| `authority::key_auths` | Legacy keys and weights | Unchanged | Receives a PQ key |
| `authority::pq_key_auths` | PQ keys and weights | 0 in legacy, map in current | Read by the legacy verifier |
| `signed_transaction::signatures` | Legacy signatures | Unchanged | Receives a PQ signature |
| `signed_transaction::pq_signatures` | PQ envelopes | 0 in legacy, vector in current | Merged into `signatures` |
| `signed_block_header::witness_signature` | Legacy block signature | 65 bytes | Replaced by the PQ signature |
| `signed_block_header::witness_pq_signature` | PQ block signature | 0 in legacy, envelope in current | Written when the witness has no PQ key |

### F.2 Sizes

| Object | Bytes |
|---|---|
| secp256k1 public key | 33 |
| secp256k1 compact signature | 65 |
| ML-DSA-87 public key | 2592 |
| ML-DSA-87 signature | 4627 |
| ML-KEM-1024 encapsulation key | 1568 |
| ML-KEM-1024 ciphertext | 1568 |
| ML-KEM-1024 shared secret | 32 |
| SLH-DSA public key | 32 for 128s, 64 for 256s |
| SLH-DSA signature | 7856 for 128s, 29792 for 256s |
| Hybrid signature | 4692, layout `[65][4627]` |
| PQ key id | 32 |
| PQ signature envelope overhead | 33 |

### F.3 Tags

`pq_public_key_type`:

| Tag | Algorithm | Exact data size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 2592 | Implemented |
| 1 | ML-DSA-65 | 1952 | Reserved, not implemented, reject with `unsupported_pq_algorithm` |
| 2 | SLH-DSA | 32 or 64 | Implemented as an agility escape hatch |
| 3 | SHA-256 key commitment | 32 | Implemented for commitment mode |

`pq_signature_type`:

| Tag | Algorithm | Exact signature size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 4627 | Implemented |
| 1 | ML-DSA-65 | 3309 | Reserved, not implemented, reject |
| 2 | SLH-DSA | Per parameter set | Implemented as an agility escape hatch |
| 3 | Hybrid | 4692 | Implemented for the transition window |

Operation tags:

| Tag | Operation | Status |
|---|---|---|
| 0 to 77 | Historical table | Frozen. Source of truth is `docs/operation-tags.csv` |
| 78 | `unblind_to_pq_account_operation` | New |
| 79 | `account_migrate_pq_operation` | New |

Do not implement ML-DSA-65 or ML-KEM-768 in this program. The tags are reserved so a later hardfork can add them without moving anything. The target suite is ML-DSA-87 and ML-KEM-1024.

### F.4 Domain separation strings

Copy these byte for byte. They are ASCII, no trailing null, no whitespace.

| Purpose | Exact string |
|---|---|
| Hybrid signature digest | `BTS-PQ-HYBRID/v1` |
| Block PQ signature digest | `BTS-PQ-BLOCK/v1` |
| P2P key schedule | `BTS-PQ-P2P/v1` |
| Light Argon2id salt prefix | `BTS-PQ-LIGHT/v1/` |
| High Argon2id salt prefix | `BTS-PQ-HIGH/v1/` |
| Memo envelope version byte | `0x01` |
| PQ key base58 prefix | `BTSMLD` |
| KEM key base58 prefix | `BTSKEM` |

### F.5 File ownership

| Type or behavior | Header | Implementation |
|---|---|---|
| Format enum, thread-local, `pq_gated` | `libraries/fc/include/fc/io/pq_format.hpp` | `libraries/fc/src/io/pq_format.cpp` |
| Exact-size PQ codecs | `libraries/fc/include/fc/io/pq_codec.hpp` | Header-only |
| `pq_public_key_type` | `libraries/protocol/include/graphene/protocol/pq_key.hpp` | `libraries/protocol/pq_key.cpp` |
| `pq_signature_type` | `libraries/protocol/include/graphene/protocol/pq_signature.hpp` | `libraries/protocol/pq_signature.cpp` |
| Signature store and digest binding | `libraries/protocol/include/graphene/protocol/pq_authorization.hpp` | `libraries/protocol/pq_authorization.cpp` |
| Authority classification | `libraries/chain/include/graphene/chain/pq_migration.hpp` | `libraries/chain/pq_migration.cpp` |
| Dual verifier | `libraries/fc/include/fc/crypto/pq_verifier.hpp` | `libraries/fc/src/crypto/pq_verifier.cpp` |

### F.6 Error codes

| Code | Raised when |
|---|---|
| `unsupported_pq_algorithm` | A reserved tag, or a tag with no compiled backend |
| `pq_signature_size_mismatch` | Declared tag and byte length disagree |
| `pq_signature_count_exceeded` | More envelopes than the authority membership cap |
| `pq_signature_budget_exceeded` | Envelope bytes exceed the chain parameter |
| `pq_duplicate_key_reference` | Two envelopes name the same key id |
| `pq_migration_address_auths_present` | Migration would drop a live address authority |
| `pq_serialization_latch` | A committee update tries to clear a latched format |
| `pq_format_mismatch` | Peer format fingerprint differs while `pq_required` is set |
| `pq_required_but_peer_is_legacy` | `pq_required` is set and the peer cannot negotiate v2 |
| `database_requires_replay` | Database schema is older than version 2 |

### F.7 Worked byte layout

An authority is the clearest case. Field order is threshold, `key_auths`, `address_auths`, then the gated `pq_key_auths`.

Legacy authority, one secp256k1 key at weight 1, encoded in legacy format:

```
01                      weight_threshold = 1
01                      key_auths count = 1
<33 bytes>              the secp256k1 key
01                      its weight
00                      address_auths count = 0
                        (pq_key_auths emits nothing)
```

The same authority encoded in current format, with no PQ keys:

```
01 01 <33 bytes> 01 00   the legacy bytes above
00                       pq_key_auths count = 0
```

The same authority in current format, with one ML-DSA-87 key at weight 1:

```
01 01 <33 bytes> 01 00   the legacy bytes above
01                       pq_key_auths count = 1
00                       pq algorithm tag 0, ML-DSA-87
<2592 bytes>             the ML-DSA-87 public key
01                       its weight
```

Three consequences follow, and every test checks one of them:

1. Under legacy, the PQ bytes are absent, not zero-length. `pack_size` is the legacy size.
2. Under current, the PQ bytes are appended after `address_auths`. No earlier byte moves.
3. A legacy reader given a current-format authority reads only the legacy prefix and leaves the PQ bytes in the stream. That is why a format mismatch must be refused at the peer level, not guessed from the bytes.

A `static_variant` would instead write `tag` plus a varint length before the key. That is the defect D1 and D2 describe, and the reason `pq_public_key_type` is a hand-written type, not a variant.

---

## Appendix G: Decision table and stop rules

Use this table when the documents leave a choice. When two rows apply, the earlier row wins.

| Situation | Do | Do not |
|---|---|---|
| A legacy byte equality test fails | Check that the new field is last and wrapped in `pq_gated`. Re-run the fixture generator. | Edit the fixture or the expected hex |
| A known-answer vector fails | Stop. Record the vector id, key, message and signature in a FIXME. | Regenerate the vector or relax the assertion |
| The build cannot find `pq_public_key_type` | Finish Task 1.3 and include `pq_key.hpp` from `types.hpp` | Forward-declare it in a random header |
| The build cannot find `fc::raw::pack` for `pq_gated` | Move the `pq_format.hpp` include to the end of `raw.hpp`, outside the `fc::raw` braces | Add a `vector<char>` fallback |
| A PQ field must be added to an old struct | Append it last, wrap it in `pq_gated`, add it last in `FC_REFLECT` | Insert it next to a related field |
| A new operation is needed | Append after tag 79 | Insert it near a similar operation |
| A PQ key must go into an authority | Put it in `pq_key_auths` | Put it in `key_auths` |
| A test is failing and time is short | Reduce scope and report the failure | Skip it, comment it out, or add `#if 0` |
| A live testnet is required | Mark the task blocked and record it in `FIXME.md` | Simulate the result and claim a pass |
| The spec and the plan disagree | Follow the spec and file a FIXME against the plan | Follow whichever is easier |
| A cryptographic primitive needs a change | Stop and tag the item `frontier` | Hand-roll the primitive |
| Two tasks define the same name differently | Follow Appendix F and report the conflict | Rename one of them |
| A sanitizer reports a warning | Fix the code | Disable the sanitizer |
| A timing test is noisy on CI | Run it nightly with the `manual` label | Delete the test |

Stop rules, restated for emphasis: never invent a cryptographic value, never weaken a check to pass a test, never move an existing tag, never serialize a PQ field in legacy format, and never claim a pass without pasted output.

---

## Appendix H: One-Page Cheat Sheet

**Print this page. Keep it visible while coding.**

### The 5 invariants that prevent chain splits

| # | Rule | Test that proves it |
|---|------|---------------------|
| 1 | `public_key_type` = 33 bytes exactly | `legacy_public_key_is_33_bytes` |
| 2 | `signature_type` = 65 bytes exactly | `legacy_signature_is_65_bytes` |
| 3 | New ops at tags 78, 79 only | `operation_tags_are_append_only` |
| 4 | PQ fields = `pq_gated<T>` appended last | `*legacy_bytes_unchanged*` |
| 5 | Two verifiers, disagreement = error | `injected_fault_is_detected` |

### Copy-paste patterns

**Add a gated field to a genesis-era struct:**
```cpp
// In the struct definition, LAST field:
fc::pq_gated<pq_public_key_type> new_pq_signing_key;
// In FC_REFLECT, LAST entry:
FC_REFLECT( witness_create_operation, ..., (new_pq_signing_key) )
```

**Thread-local format scope (use in EVERY test):**
```cpp
fc::raw::scoped_pq_format guard( fc::raw::pq_format::legacy ); // or current
// test code here
// guard destructor restores previous format automatically
```

**Exact-size PQ codec (never FC_REFLECT):**
```cpp
// Header:
struct pq_public_key_type {
    uint8_t tag;
    std::vector<char> data;  // exact size per tag
    // Hand-written pack/unpack/pack_size only
};
```

**Dual verifier call (every PQ verify):**
```cpp
auto result = fc::pq::verify_mldsa87(pubkey, msg, sig);
if (!result.agree()) {
    fc::pq::verifier_disagreement_count(); // increments
    elog("PQ verifier disagreement!");
    return false;
}
```

### File:line map for the 3 most common fixes

| Symptom | File:line | Fix |
|---------|-----------|-----|
| Legacy key grew by 1 byte | `types.hpp:374` | Remove `FC_REFLECT(public_key_type, (_variant))`; restore upstream |
| `pack` not found for `pq_gated` | `raw.hpp:end` | Move `#include <fc/io/pq_format.hpp>` AFTER `} } // fc::raw` |
| Operation tag shifted | `operations.hpp:98-128` | Delete inserted tag 42; append new ops at 78, 79 |

### Error message → fix

| Error | What it means | Fix |
|-------|---------------|-----|
| `reference to 'optional' is ambiguous` | `std::optional` vs `fc::optional` | Qualify as `fc::optional<...>` in wallet.hpp |
| `cannot convert const public_key_type` | Variant type in printer | Finish Task 1.3; do not patch printer |
| `unsupported_pq_algorithm` | Reserved tag (1, ML-DSA-65) hit | Reject; do not implement |
| `pq_signature_size_mismatch` | Tag 0 but not 4627 bytes | Check exact length before verify |
| `pq_format_mismatch` | Peer fingerprint differs | Do not downgrade; close connection |
| `pq_serialization_latch` | Vote tried to clear latch | Reject; latch is one-way |

### Commit message template (use exactly)

```
<type>(<scope>): <one-line summary>

Task: <task id>
Command: <exact command run>
Exit: 0
Cases: <number from test output>
Output (last 3 lines):
<last 3 lines pasted verbatim>
```

### Stop and FIXME template

```
# FIXME: <task id> - <one line>
Command: <command that failed>
Error: <full error text>
Tried: <what you changed>
Spec section: <e.g., 4.2, F.3>
Blocker: <why you cannot proceed without guessing>
```

---

*End of BTS-PQ-1-A3 Consolidated Repair and Hardening Specification*
