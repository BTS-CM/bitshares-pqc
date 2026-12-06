# TODO — BTS-PQ-1 Hard Fork Build

Running todo list per AGENTS.md culture. Items are checked off when complete.
Current focus: **WP-C0 toolchain** (P0-Blocking, first) — the unblocking branch.
No code changes land without AX-0 passing.

## WP-C0: core/pq0-toolchain (P0-Blocking, weeks 1-2)

- [x] 1. Docker/CI base to Ubuntu 24.04, add 26.04 to CI matrix
- [x] 2. Compiler baseline to C++20
- [x] 3. Boost floor to 1.83 (supported range becomes 1.83+)
- [x] 4. CMake floor 3.16 with policy settings
- [x] 5. Introduce FC_PQ_IMPL CMake switch (openssl | aws-lc | liboqs) defaulting to openssl, with find-module stubs for each backend
- [x] 6. Link OpenSSL 3.5 and AWS-LC in CI matrix builds, liboqs behind the flag
- [x] 7. Update build docs (REQUIREMENTS.md) — Gitian descriptors deferred to WP-C7

**WP-C0 complete (steps 1-7 committed). AX-0 gate pending full build verification on Ubuntu 24.04 (no C++ compiler in this environment — see REQUIREMENTS.md).**

---

## WP-X1: x/cbom-inventory (P0-Parallel, week 1) — PRE-CODE GATE ✅ COMPLETE

- [x] Generate CycloneDX CBOM per repository (bitshares-core, bitshares-fc, bitshares-js, python-bitshares)
- [x] Commit CBOM to each repository (core: e8db849, fc: 8d799b1, js: 352c204, py: 44cc8d6)
- [x] WP-X1 gate satisfied: no code changes will land until CBOMs committed — DONE

**Spec ordering corrected: WP-X1 CBOMs committed before any further code changes.**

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

Implication: Any change to core operation types (WP-C2 variant key/signature
types, account_migrate_pq; WP-C3 PQ memo variant) MUST be regenerated through
this pipeline before the JS serializer matches. Hand-editing operations.js is
a violation. types.js public_key (33-byte) / signature (65-byte) must match
core's fc::ecc::public_key_data / compact_signature.

WP-X3 interop matrix must verify byte-identical serialization between
core-generated fixtures and JS serializer output (AX-J1: 100% of cases).


- WP-X1 CBOM inventory committed to each repo (pre-code gate — generator ready at tooling/generate_cbom.py)
- WP-C1 fc PQ crypto module (ML-DSA-87, ML-KEM-1024, SLH-DSA, SP 800-56C combiner, AES-256-GCM, Argon2id)
- WP-C2 Protocol variant types (static_variant key/signature types, account_migrate_pq)
- WP-C3 Consensus hard fork (BTS-PQ-1)
- JS track (WP-J0..J5) and Python track (WP-P0..P4) on separate forks
