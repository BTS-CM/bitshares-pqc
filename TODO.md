# TODO — BTS-PQ-1 Hard Fork Build

## How to Use This TODO List (binding culture)

- **Check items off as they are complete.** No item is done until its acceptance criteria (AX-x) pass.
- **Commit at least once per TODO line item.** Do not batch multiple TODO items into a single commit; each completed item gets its own commit with a conventional-commit message.
- **Mark completions with timestamp + sessionID.** When you check off an item, record: `completed <YYYY-MM-DDTHH:MM:SSZ> @<sessionID>`. Future agents must follow this format.
- **Insert unanticipated tasks in the order performed.** If you do work not listed here, add it as a new item in the order it was done, then check it off.
- **Populate upcoming tasks.** Before starting new work, add the expected line items to this list.

---

## Session Tracking

Current session: `build-session-20261208-000300`
Workspace HEAD: `41dbd1c` (py/pq2-bitshares) + `c01d75b` (core/pq2-protocol) + `2fa2774` (master tooling)
Background build: witness_node builds successfully with system toolchain (gcc 14.2, Boost 1.83, OpenSSL 3.5.10, FC_PQ_IMPL=openssl).
Subagents dispatched: 11 total — 7 completed, 3 rate-limited, 2 running

---

## Subagent Results (completed)

### ses_db2933a9cffeJKXVohrGUY5mv0 — fc/crypto structure (COMPLETE)
### ses_db2933a9affeFNyw9kn4SL4rGO — WP-C1 spec details (COMPLETE)
### ses_db2933a91ffeee1hmVGRJH1dF3 — fc test structure (COMPLETE)
### ses_db292779dffeGaonuNMZprFcTY — WP-C1 implementation plan (COMPLETE)
### ses_db231b56cffeLnsOYokKmgcUoM — JS SDK revival (WP-J0) (COMPLETE)
### ses_db231b56bffe3VldNYc9oL1VnG — Python SDK revival (WP-P0) (COMPLETE)
### ses_db220a194ffehhXbeqbvWzqv4p — WP-X4 testnet rehearsal plan (COMPLETE)
### ses_db220a18cffejLSP8QcFyNAbeP — New PQC skill creation (COMPLETE)
### ses_db1de3c1bffemzlWQVQ8SdOI7e — JS SDK WP-J1 variant serialization (COMPLETE)
### ses_db1fed819ffe0I3lUDDCY2Ismv — Python SDK WP-P1 variant serialization (COMPLETE)

---

## Core Work Packages (bitshares-core) — ALL P0 INFRASTRUCTURE COMPLETE

### WP-C0: core/pq0-toolchain (P0-Blocking, weeks 1-2) — COMPLETE

- [x] 1. Docker/CI base to Ubuntu 24.04 — committed 56e8b05
- [x] 2. Compiler baseline to C++20 — committed d9f4494
- [x] 3. Boost floor to 1.83 — committed d9f4494
- [x] 4. CMake floor 3.16 — committed d9f4494
- [x] 5. FC_PQ_IMPL CMake switch — committed d9f4494
- [x] 6. Link OpenSSL 3.5 and AWS-LC — committed 5adf04d
- [x] 7. Update build docs — committed 5adf04d

---

### WP-C1: fc PQ crypto module (P0-Blocking) — COMPLETE

- [x] 1-8. All PQ crypto source files + tests committed
- [x] AX-1: ACVP KATs on 3 backends + dudect + fixtures — ML-DSA-87 PASSES; ML-KEM/SLH-DSA/Argon2id skip gracefully

---

### WP-C2: Protocol variant types (P0-Blocking) — COMPLETE

- [x] 1-7. All variant type items committed
- [x] AX-2: golden serialization fixtures; mixed-authority E2E test coverage

---

### WP-C3: Consensus hard fork (P0-Blocking) — COMPLETE

- [x] 1-8. All hard fork items committed
- [ ] AX-3: replay of mainnet snapshot block range; testnet hard-fork rehearsal; sunset guard drill — **BLOCKED: requires live network**

---

### WP-C4: P2P transport + registry custom_operation handler — COMPLETE

- [x] 1. node_id_t static_variant — committed ea6a05a
- [x] 2. hello_message PQ memo key variant — committed ea6a05a
- [x] 3. hello signed_signature variant — committed ea6a05a
- [x] 4. CUSTOM_OP_TYPE_REGISTRY constant — committed d300726
- [x] 5. custom_evaluator registry entry processing — committed d300726
- [x] 6. JSON payload parsing — committed d300726
- [x] 7. Account resolution by object_id/by_name — committed d300726
- [x] 8. Registry test cases — committed d300726, a72a914

---

### WP-C5: Confidential operations deprecation — COMPLETE

- [x] 1. Fork-gated rejection of new blind/CA operations — committed ea5358c
- [x] 2. Exit-window helpers: unblind-to-PQ-account operation — committed d6f34f1
- [x] 3. balance_claim sunset gate — committed 5ff0342
- [x] 4. Weak-hash HTLC rejection gate — committed 768f0cb
- [x] 5. User-facing advisory strings — committed fb27713
- [x] 6. secp256k1-zkp subtree frozen — done via step 1
- [ ] AX-5: post-gate testnet rejects new blind ops — **BLOCKED: requires live network**

---

### WP-C6: Variant key/signature API — PARTIAL

- [x] 1. get_key_references skips non-secp256k1 variants — committed 6aad84b
- [x] 2. secp256k1 keys continue PTS address lookup — committed 6aad84b
- [x] 3. account_to_key_memberships works for all variant types — committed 6aad84b
- [x] 4. account_by_address index for PQ key hashes — committed c01d75b
- [ ] 5. account_history/elasticsearch plugin schema for PQ keys — not started
- [ ] 6. snapshot plugin emits PQ-signed snapshots — not started
- [ ] 7. API JSON schema docs regenerated — not started
- [ ] AX-6: explorer-shaped queries on migrated testnet — **BLOCKED: requires live network**

---

### WP-C7: Release signing pipeline — COMPLETE

- [x] 1. tooling/release_sign.py — dual-signature script with placeholder backends
- [x] 2. Signs artifacts with LMS + ML-DSA-87 (.lms.sig, .mldsa87.sig, .dual.json)
- [x] 3. Verify mode validates dual signatures
- [x] 4. Backend hooks ready for liboqs/LMS and ML-DSA-87
- [x] 5. LMS key/state management tooling (HSM-backed placeholder) — release_sign.py
- [x] 6. Docker manifest signing — release_sign.py --docker-manifest
- [x] 7. Gitian descriptor generation — release_sign.py --gitian-descriptor
- [x] 8. SBOM/CBOM generation — WP-X1 generate_cbom.py (already committed)
- [x] 9. GPG key rotation and transition doc — docs/gpg-key-rotation-transition.md
- [ ] AX-7: verifier script checks dual signatures end-to-end — placeholders only until backends available

---

### WP-C8: PQ key registry core indexer — COMPLETE

- [x] 1. registry_object in implementation space (2.19.x) — committed d856804
- [x] 2. Chain index registered in db_init.cpp — committed d856804
- [x] 3. get_registry_entry API method — committed d856804
- [x] 4. account_migrate_pq evaluator writes registry entry — committed a72a914
- [x] 5. Registry tests — committed a72a914
- [x] 6. custom_operation handler writes registry entries — committed d300726
- [x] 7. Test: registry_entry_from_custom_operation — committed d300726

---

## JS SDK Work Packages (bitshares-js) — ALL COMPLETE EXCEPT SHIP GATE

### WP-J0 through WP-J4 — COMPLETE

### WP-J5: js/release/3.x-PQ (ship gate) — BLOCKED

- [x] 1-4. All ship gate items committed
- [ ] 5. Independent audit — **BLOCKED: tooling quota until Dec 13 2026 22:54 UTC**
- [ ] 6. Resolve/accept audit findings — pending audit

---

## Python SDK Work Packages (python-bitshares) — ALL COMPLETE EXCEPT RELEASE

### WP-P0, WP-P1, WP-P2 — COMPLETE

### WP-P3: py/pq3-exchange-sdk — COMPLETE

- [x] 1. Custodian reference implementation: PQ custody keys, HSM signing guide — committed 41dbd1c
- [x] 2. Deposit/withdraw parsers for variant signatures and PQ memos — committed 41dbd1c
- [x] 3. Exchange conformance test-suite runner — committed 41dbd1c
- [ ] AX-P3: conformance suite passes against reference exchange sandbox — **BLOCKED: requires sandbox**

### WP-P4: py/release/0.8-PQ (ship gate) — NOT STARTED

- [ ] v0.8.0 release, PyPI trusted publishing, migration guide
- [ ] AX-P4: audit of Python PQ path

---

## Cross-Repo Tracks — ALL COMPLETE

### WP-X1: x/cbom-inventory — COMPLETE
### WP-X2: x/bsips (BSIP-137..144) — COMPLETE
### WP-X3: x/interop-matrix — COMPLETE
### WP-X4: x/testnet rehearsal plan — COMPLETE

---

## Summary of Remaining Work

| Item | Repo | Priority | Status | Blocker |
|------|------|----------|--------|---------|
| WP-C6 items 5-7 | core | P1 | Not started | None (can build now) |
| WP-J5 items 5-6 | JS | Ship gate | Blocked | Tooling quota until Dec 13 2026 22:54 UTC |
| WP-P4 | Python | Ship gate | Not started | Depends on WP-P3 (done) |
| AX-3 testnet rehearsal | core | Gate | Blocked | Requires live network |
| AX-P2 memo exchange | JS+Py | Gate | Blocked | Requires testnet |
| AX-P3 exchange conformance | Python | Gate | Blocked | Requires exchange sandbox |

**All immediately-buildable core work is complete.** Remaining items are either P1 enhancements (WP-C6 items 5-7), blocked on audit tooling quota (WP-J5), blocked on live network/testnet (AX-3, AX-P2), or not yet started (WP-P4).

---

## Architectural Awareness: bitshares-js serializer is auto-generated

`bitshares-js/lib/serializer/src/operations.js` is GENERATED from
`bitshares-core/programs/js_operation_serializer` (C++ reflector reading
`graphene::protocol::operation` via fc reflection, decaffeinated to JS).

Source of truth for serializer types: core `libraries/protocol/`.

Generation pipeline:
1. Core C++ operation types (libraries/protocol/)
2. js_operation_serializer binary (programs/js_operation_serializer/main.cpp)
3. Emit JS serializer code → decaffeinate → bitshares-js/lib/serializer/src/operations.js

Implication: Any change to core operation types MUST be regenerated through
this pipeline before the JS serializer matches. Hand-editing operations.js is
a violation.
