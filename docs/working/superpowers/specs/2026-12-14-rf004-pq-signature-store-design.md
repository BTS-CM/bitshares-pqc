# RF-004 slice 1: PQ signature store coverage

**Date:** 2026-12-14
**TODO item:** RF-20261214-004 (missing core PQ gate coverage)
**Sub-item:** Task 2.2, PQ signature store with cheap rejection
**Owner repo:** bitshares-core
**Status:** design for approval before build

## Intent

RF-20261214-004 is the missing gate-blocking core PQ test coverage. This slice
covers the highest-risk unit in that set, the PQ signature store
(`graphene::protocol::pq_signature_store`). The store is the boundary where an
attacker controls the declared signature count and key references, so its
cheap-rejection rules are a denial-of-service control on the consensus path.

Success is an executable suite that proves each cheap-rejection rule, the
budget accounting, the accessors, and the hybrid-leg digest binding, plus any
production bug the tests expose fixed with its own evidence.

## Why this unit first

- The store implementation exists and is already wired into
  `libraries/chain/db_block.cpp` and `libraries/app/database_api.cpp`, but no
  test exercises it. No runtime evidence backs the DoS claim.
- It is self-contained. No P2P network, no live chain, no crypto key generation
  are needed to test the cheap-rejection rules, so it completes in one build
  cycle.
- The remaining RF-004 suites depend on broader machinery (block serving over
  P2P, witness signing, cross-language state hash) and are ordered after this
  one.

## Current implementation (what the tests must match)

`libraries/protocol/include/graphene/protocol/pq_authorization.hpp` and
`libraries/protocol/src/pq_authorization.cpp`:

- Constructor `pq_signature_store(uint32_t max_count = 10000, uint64_t max_bytes = 1000000)`.
- `add(const pq_signature_type&)` rejects, in order: unsupported tag,
  wrong signature length, duplicate `key_ref`, count cap, byte cap.
- Accessors: `size()`, `total_bytes()`, `key_refs()`, `signatures()`,
  `has_key_ref()`, `find_signature()`.
- `static hybrid_leg_digest(chain_id, tx_digest, classical_sig, key_ref)` returns
  `SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_ref)`.
- Exceptions: `pq_signature_invalid_tag`, `pq_signature_over_length`,
  `pq_signature_duplicate_key_ref`, `pq_signature_count_exceeded`,
  `pq_signature_byte_budget_exceeded`, all under `pq_signature_store_exception`.
- `expected_sig_size`: 0 to 4627, 1 to 3309, 3 to 4692, 2 variable by leading
  parameter byte (0x03 to 7856 total, 0x07 to 29792 total).

The repair plan's task card names a different constructor
`(const signed_transaction&, chain_id, max_signatures, max_bytes)` and a
`verify()`/`over_budget()` API. That card predates the landed code. This spec
tests the landed API instead, and records the difference.

## Goals

- One suite, `tests/tests/pq_signature_store_tests.cpp`, that proves every cheap
  rejection rule, the accounting, the accessors, and the digest binding.
- A timing case that proves a large batch of invalid signatures is rejected
  without expensive work, with a generous bound so it does not flake.
- Fix any defect the suite exposes, with a regression case per fix.

## Non-goals

- Rewriting the store to the plan card's API. The landed API is in use by
  `db_block.cpp` and `database_api.cpp`.
- Cryptographic verification of PQ signatures. `add()` runs no crypto; this
  suite checks the boundary that runs before crypto.
- Block serving format, witness, migration, address-auth, state hash, and API
  arity suites. Those are RF-004 follow-on slices.
- Authority membership resolution. The store answers only "is this envelope
  cheap-acceptable", authority checks live elsewhere.

## Anti-goals (would make this a failure even if tests pass)

- A timing assertion tight enough to fail on a loaded CI machine.
- Tests that assert implementation details (vector order, internal fields)
  rather than the contract.
- Marking RF-004 complete after one slice.

## Approaches considered

1. Acceptance tests against the landed store, fix only what the tests expose.
   Smallest surface, matches the code already on the consensus path, completes
   this session. Chosen.
2. Rewrite to the plan card API (`verify()`, `over_budget()`, transaction
   constructor). More work, changes call sites in `db_block.cpp` and
   `database_api.cpp`, and the crypto-verification test would need real ML-DSA
   keys. Rejected for this slice.
3. Add a verification-backend hook so a counting backend can assert zero
   verification calls. This is the plan card's intent, but the landed boundary
   already runs no crypto in `add()`, so a hook adds production surface for a
   property the current structure gives for free. Deferred.

## Design

New file `repos/bitshares-core/tests/tests/pq_signature_store_tests.cpp`,
suite name `pq_signature_store_tests`. CMake picks it up through
`file(GLOB UNIT_TESTS "tests/*.cpp")`, so no CMake edit is needed.

Helpers in the file:

- `make_sig(tag, key_ref_byte, sig_size, param_byte)` builds a `pq_signature_type`
  with a filled `fc::sha256` key reference and a filled payload.
- `expect_throw(code, fn)` checks the thrown `fc::exception` code.

Cases:

1. `valid_ml_dsa_87_accepted`: tag 0, 4627 bytes, distinct key ref, asserts
   `size() == 1`, `total_bytes() == 1 + 32 + 4627`, `has_key_ref`, `find_signature`.
2. `invalid_tag_rejected`: tag 4, asserts `pq_signature_invalid_tag`.
3. `over_length_rejected`: tag 0, 4626 bytes, asserts `pq_signature_over_length`.
4. `under_length_rejected`: tag 0, 4628 bytes, asserts `pq_signature_over_length`.
5. `slh_dsa_parameter_sets`: tag 2 with 0x03 and 7856 accepted, 0x07 and 29792
   accepted, 0x05 and any length rejected, empty payload rejected.
6. `duplicate_key_ref_rejected`: two valid envelopes with the same key ref,
   second asserts `pq_signature_duplicate_key_ref`.
7. `count_cap_enforced`: cap 2, three distinct key refs, third asserts
   `pq_signature_count_exceeded`.
8. `byte_budget_enforced`: `max_bytes` below one envelope, asserts
   `pq_signature_byte_budget_exceeded`.
9. `accessors_stable`: multiple distinct envelopes, assert `key_refs()` and
   `signatures()` sizes, and `find_signature` returns the matching payload.
10. `ten_thousand_rejected_cheaply`: one valid envelope occupies the store,
    then 50,000 over-length envelopes are added inside a loop and each must
    throw `pq_signature_over_length`. Assert the wall time is under a generous
    second bound and that the store size is unchanged. This proves rejection
    happens before insertion and without per-signature crypto.
11. `hybrid_leg_digest_binding`: digest is deterministic; flipping one
    `classical_sig` byte changes it; changing `key_ref` changes it; changing
    `tx_digest` changes it.

Any defect found gets a minimal fix in `pq_authorization.cpp` or `.hpp` with a
case that fails before and passes after.

## Constraints

- Build on low priority: `nice -n 19 cmake --build build --target chain_test -j3`.
- Run with `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000`.
- Tests are read-only reviewers of behavior; no source of truth duplicated.
- One logical change per commit, conventional message.

## Risks

- Timing case flake. Mitigation: one-second bound for 50,000 O(1) rejections is
  roughly 200x headroom.
- Hidden defect that makes a case fail. Mitigation: fix it and add the
  regression case, record the fix in FIXME.md.
- The store's tag-2 unsupported parameter set reports `pq_signature_over_length`
  rather than `pq_signature_invalid_tag`. The spec accepts the landed behavior
  and asserts the actual code, and notes the naming as a possible later change.

## Acceptance criteria

- `--run_test=pq_signature_store_tests` exits 0.
- Every case above is present and asserts the named exception or value.
- The full rebuild keeps `operation_unit_tests`, `wire_corpus_tests`,
  `pq_gated_fields_tests`, `registry_tests`, `pq_memo_tests`, and
  `governance_invariant_tests` green.
- RF-20261214-004 gains a checked sub-item with evidence; the remaining suites
  stay listed.

## Follow-on order for the rest of RF-004

1. `wire_compat_tests.cpp` (fixtures exist, low risk).
2. `format_serving_tests.cpp` plus completing block serving
   (`serialization_format_for_block` is defined but never called, and
   `fetch_block_for_serving` does not apply the format).
3. `pq_witness_tests.cpp`, `pq_migration_tests.cpp`, `pq_address_auth_tests.cpp`.
4. `state_hash_tests.cpp` plus `tooling/state_hash_reference.py`, resolving the
   AD-04 scope question first.
5. `api_arity_tests.cpp`, which overlaps R8-AD-38.

## Rulings during the review fix pass

- A zero `max_bytes` means "no budget enforced". The chain-parameter getter
  returns 0 when the extension is unset and its declaration says so. The store
  now accepts on a zero budget. Cost if wrong: a deployment that intended a
  zero-byte cap cannot express it; no deployment does, and 0 already means
  "unset" everywhere in `chain_parameters`.
- The digest test now recomputes the SHA-384 over the documented byte layout
  independently, so the domain string, input order, and all four inputs are
  pinned. This closes the review finding that a digest ignoring `chain_id` or
  the domain string would still pass.
- The mass-rejection case reuses one prepared bad envelope and asserts both
  `size()` and `total_bytes()` are unchanged, so it measures the store and not
  test-side allocation.
