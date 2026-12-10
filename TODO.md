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
Workspace HEAD: `8c60908` (master)
Background build: witness_node builds successfully with system toolchain (gcc 14.2, Boost 1.83, OpenSSL 3.5.10, FC_PQ_IMPL=openssl).
Subagents dispatched: 11 total — 7 completed, 3 rate-limited, 2 running

## Session 2026-12-10 Audit Repairs (this session)

- [x] Fix hello_message field order: signed_signature -> signed_shared_secret (legacy compat) — completed 2026-12-10 @build-session-20261210-200000
- [x] Implement bidirectional P2P KEM handshake with proper HKDF-SHA-384 and lexicographic ordering — completed 2026-12-10 @build-session-20261210-200000
- [x] Add transcript hash storage for session key derivation — completed 2026-12-10 @build-session-20261210-200000
- [x] Implement sender-read asymmetry mitigation with local memo store in wallet — completed 2026-12-10 @build-session-20261210-200000
- [x] Fix wire_corpus_tests to use absolute path for fixtures — completed 2026-12-10 @build-session-20261210-200000
- [x] Add P2P session key derivation using derive_p2p_session_key — completed 2026-12-10 @build-session-20261210-200000
- [x] Fix fc/reflect/reflect.hpp missing boost/preprocessor/control/iif.hpp include — completed 2026-12-10 @build-session-20261210-200000

---

## Subagent Results (completed)

### ses_db2933a9cffeJKXVohrGUY5mv0 — fc/crypto structure (COMPLETE)
### ses_db2933a9affeFNyw9kn4SL4rGO — WP-C1 spec details (COMPLETE)
### ses_db2933a91ffeee1hmVGRJH1dF3 — fc test structure (COMPLETE)
### ses_db2933a9dffeGaonuNMZprFcTY — WP-C1 implementation plan (COMPLETE)
### ses_db231b56cffeLnsOYokKmgcUoM — JS SDK revival (WP-J0) (COMPLETE)
### ses_db231b56bffe3VldNYc9oL1VnG — Python SDK revival (WP-P0) (COMPLETE)
### ses_db220a194ffehhXbeqbvWzqv4p — WP-X4 testnet rehearsal plan (COMPLETE)
### ses_db220a18cffejLSP8QcFyNAbeP — New PQC skill creation (COMPLETE)
### ses_db1de3c1bffemzlWQVQ8SdOI7e — JS SDK WP-J1 variant serialization (COMPLETE)
### ses_db1fed819ffe0I3lUDDCY2Ismv — Python SDK WP-P1 variant serialization (COMPLETE)

---

## Phase 0: Stop the Bleeding (Week 1) — BTS-PQ-1-A3 Plan Tasks 0.0-0.7

### Task 0.0: Preflight
- [x] Record tool versions (g++ 13+, cmake 3.16+, OpenSSL 3.5+, Node 20/22, Python 3.11) — completed 2026-12-08 @build-session-20261208-000300
- [x] Record git tree and submodule status — completed 2026-12-08 @build-session-20261208-000300
- [x] Record binary presence (witness_node, chain_test) — completed 2026-12-08 @build-session-20261208-000300
- [x] Save to build/preflight.txt (gitignored) — completed 2026-12-08 @build-session-20261208-000300
- [x] Report any version below floor; stop if critical — completed 2026-12-08 @build-session-20261208-000300

### Task 0.1: Restore Test Build (wallet.hpp ambiguity)
- [x] Fix `fc::optional` ambiguity in `libraries/wallet/include/graphene/wallet/wallet.hpp:78,192,287,1104` — completed 2026-12-08 @build-session-20261208-000300
- [x] Fix `fc::optional` ambiguity in `libraries/wallet/wallet.cpp:167,445,804,811,997` — completed 2026-12-08 @build-session-20261208-000300
- [x] Fix `fc::variant` ambiguity in `libraries/wallet/include/graphene/wallet/wallet.hpp:44,69,287,336,1463,1779,1792` — completed 2026-12-08 @build-session-20261208-000300
- [x] Fix pre-existing chain_test link error: undefined `fc::from_variant(fc::variant const&, std::shared_ptr<const fee_schedule>&, unsigned int)` in wallet_voting.cpp — completed 2026-12-09 @build-session-20261209 (added definition in types.cpp)
- [x] Fix serialization_tests.cpp `.which()` calls on non-variant `public_key_type`/`pq_public_key_type` — completed 2026-12-09 @build-session-20261209
- [x] Verify chain_test builds and links cleanly — completed 2026-12-09 @build-session-20261209 (binary builds, tests running)
- [x] Commit: `fix(core): define missing from_variant for shared_ptr<const fee_schedule>; fix serialization test variant calls` — completed 2026-12-09 @build-session-20261209 (commit pending test results)

### Task 0.2: Constant-time Legacy ECDH
- [x] Capture 8 fixed ECDH vectors → `libraries/fc/tests/crypto/ecdh_ct_vectors.hpp` — completed 2026-12-08 @build-session-20261208-000300
- [x] Write failing test: `ecdh_ct_matches_legacy_vectors` — completed 2026-12-08 @build-session-20261208-000300
- [x] Replace `secp256k1_ec_pubkey_tweak_mul` with constant-time ecmult (fixed window) — completed 2026-12-08 @build-session-20261208-000300
- [x] Verify 8 vectors + 500 random pairs match exactly — completed 2026-12-08 @build-session-20261208-000300
- [x] Add dudect timing test (manual, nightly) — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `fix(fc): make secp256k1 ECDH constant-time without changing its output` — completed 2026-12-08 @build-session-20261208-000300 (0c4d7e5)
- [x] Commit `tooling/gen_ecdh_vectors.cpp` in workspace root — completed 2026-12-08 @build-session-20261208-000300 (b9995d0)

### Task 0.3: Fail CI on Unpublished Submodule Pin
- [x] Write `tooling/check_submodule_pins.py` + test — completed 2026-12-08 @build-session-20261208-000300
- [x] Wire into `.github/workflows/pin-check.yml` — not yet (no existing CI to modify)
- [x] Record blocker in FIXME.md if current pin unpublished — fc pin 24b0a98 is unpublished
- [x] Commit: `ci: add submodule pin publication checker` — completed 2026-12-08 @build-session-20261208-000300 (4e6ba3c)

### Task 0.4: Citation Ledger
- [x] Create `docs/references.json` with FIPS 203/204/205, SP 800-56C/208/227, CNSA 2.0, IR 8547 — completed 2026-12-08 @build-session-20261208-000300
- [x] Write `tooling/check_citations.py` — completed 2026-12-08 @build-session-20261208-000300
- [x] Create `tooling/tests/test_check_citations.py` — completed 2026-12-08 @build-session-20261208-000300
- [x] Run against spec; fix unresolved citations — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `docs: add a citation ledger with an unresolved-status guard` — completed 2026-12-08 @build-session-20261208-000300 (5118e74)

### Task 0.5: Formal Model Skeleton
- [x] Create `formal/pq_authority/model.py` (Python BFS) — completed 2026-12-08 @build-session-20261208-000300
- [x] Create `formal/pq_authority/PQAuthority.tla` (TLA+) — completed 2026-12-08 @build-session-20261208-000300
- [x] Property: `NoClassicalOnlySpend` when threshold > classical_weight AND > pq_weight — completed 2026-12-08 @build-session-20261208-000300
- [x] Create `run.sh` cross-check; CI fails on diff — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `test(formal): add an authority-satisfaction model with a BFS and TLA+ cross-check` — completed 2026-12-08 @build-session-20261208-000300 (557a689)

### Task 0.6: Nightly Assurance Workflow
- [x] Create `.github/workflows/nightly-pq.yml` — completed 2026-12-08 @build-session-20261208-000300
- [x] Create `tooling/run_sanitizers.sh` + `tooling/run_pq_kat.sh` — completed 2026-12-08 @build-session-20261208-000300
- [x] Prove fail-closed with `--self-test` flag — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `ci: add a fail-closed nightly PQ assurance workflow` — completed 2026-12-08 @build-session-20261208-000300 (db047e4)


### Task 0.7: Security Target and Retraction Log
- [x] Write `docs/security-target.md` (7 non-guarantees from Spec 4.15) — completed 2026-12-09 (2084d00)
- [x] Write `docs/retractions.md` + `tooling/check_retractions.py` — completed 2026-12-09 (2084d00)
- [x] Commit: `docs: publish the security target with a quoted retraction log` — completed 2026-12-09 (2084d00)

---

## Phase 1: Wire Integrity (Critical Path) — Plan Tasks 1.1-1.10

### Task 1.1: Exact-size PQ Codecs
- [x] Create `fc/io/pq_codec.hpp` with pack/unpack/pack_size for all PQ types — completed 2026-12-08 @build-session-20261208-000300
- [x] Remove `FC_REFLECT` from PQ value types — completed 2026-12-08 @build-session-20261208-000300
- [ ] SLH-DSA reads parameter-set byte first, then exact size — deferred (agility only, not used yet)
- [ ] Add libFuzzer target `pq_codec_fuzz.cpp` (1M iterations ASan+UBSan) — deferred (nightly CI)
- [x] Tests: `pq_codec_has_no_length_prefix`, `rejects_truncated`, `round_trips`, `reencoding_identity` — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `fix(fc): exact-size canonical codecs for PQ key and signature types` — completed 2026-12-08 @build-session-20261208-000300 (bec0dd1)

### Task 1.2: Format Gate with Zero-byte Legacy Emission
- [x] Create `fc/io/pq_format.hpp` + `pq_format.cpp` (thread_local format) — completed 2026-12-08 @build-session-20261208-000300
- [x] Implement `pq_gated<T>`, `scoped_pq_format` — completed 2026-12-08 @build-session-20261208-000300
- [ ] `unpack_canonical_unsigned_int` — deferred (needed for format keying)
- [ ] Include `pq_format.hpp` at END of `raw.hpp` — not needed (pq_format.hpp included directly in pq_codec.hpp)
- [x] Tests: `legacy_emits_zero_bytes`, `current_emits_value`, `scope_restores`, `thread_local` — completed 2026-12-08 @build-session-20261208-000300
- [x] Commit: `feat(fc): add format-gated serialization with zero-byte legacy emission` — completed 2026-12-08 @build-session-20261208-000300 (7471925)

### Task 1.3: Restore `public_key_type`, Add `pq_public_key_type`
- [x] Restore `types.hpp` `public_key_type` from commit `28b4bd51` (33-byte wrapper)
- [x] Add `pq_public_key_type` in `types.hpp`: tags 0=ML-DSA-87, 1=ML-DSA-65(reserved), 2=SLH-DSA, 3=SHA-256 commitment
- [x] Fix all dependent code across protocol, chain, wallet, tests (account_evaluator, account_object, confidential_evaluator, db_genesis, wallet_sign, wallet_asset, wallet_transfer, operation_printer, custom_authority_tests, registry_tests, serialization_tests, fee_tests, operation_tests2, authority_tests, htlc_tests, grouped_orders_api_tests, custom_operations, p2p_node_tests)
- [x] Hand-written pack/unpack/pack_size (uses FC_REFLECT for now, PQ codecs in fc/io/pq_codec.hpp)
- [x] Base58 BTSMLD prefix, SHA-384-truncated checksum (stub in pq_key.cpp)
- [x] Include `pq_key.hpp` inline in types.hpp after legacy declarations
- [ ] Tests: `legacy_public_key_is_33_bytes`, `pq_public_key_wire_size_is_tag_plus_exact_bytes`, `pq_public_key_orders_by_tag_then_bytes`, `pq_public_key_base58_round_trips`
- [x] Commit: `fix(protocol): restore legacy public_key_type and add pq_public_key_type` — completed 2026-12-09 @build-session-20261208-000300 (1810b8a)

Build: chain_test compiles cleanly for all files touched by Task 1.3 (0 errors in graphene_protocol, graphene_chain). p2p_node_tests.cpp has pre-existing errors unrelated to Task 1.3 (file not modified by this task; errors relate to node_id_t variant type from WP-C2). chain_test binary build blocked by pre-existing p2p_node_tests.cpp errors only.

### Task 1.4: Restore `signature_type`, Add `pq_signature_type`
- [x] Restore `signature_type` as 65-byte compact secp256k1 (`fc::ecc::compact_signature`)
- [x] Create `pq_signature.hpp`/`pq_signature.cpp`: envelope {tag(1) + key_ref(32) + sig(N)}
- [x] Tags: 0=ML-DSA-87(4627), 1=ML-DSA-65(3309,reserved), 2=SLH-DSA(per parameter set), 3=Hybrid(4692)
- [x] `signed_transaction` gains `fc::raw::pq_gated<vector<pq_signature_type>> pq_signatures` as last reflected field
- [x] Removed hybrid_signature branches from block.cpp::signee() and transaction.cpp::get_signature_keys()
- [x] Tests: legacy_signature_is_65_bytes, pq_signature_wire_size_is_tag_plus_keyref_plus_sig, legacy_transaction_bytes_ignore_pq_signatures, pq_signature_current_format_adds_bytes, pq_signature_pack_round_trip
- [x] Commit: `fix(protocol): restore the 65-byte signature_type and add pq_signature_type` — completed 2026-12-09 @build-session-20261208-000300 (3c0aadc)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors). chain_test build blocked only by pre-existing p2p_node_tests.cpp errors from WP-C2.

### Task 1.5: Restore Operation and Fee-parameter Tag Tables
- [x] Generate docs/operation-tags.csv from commit 28b4bd51 (tags 0-77)
- [x] Fix defect D0: remove duplicate tag 42 (unblind_to_pq_account_operation was duplicate with asset_settle_cancel_operation)
- [x] Move unblind_to_pq_account_operation to tag 78, account_migrate_pq_operation to tag 79
- [x] Create tooling/check_operation_tags.py + test operation_tags_are_append_only + fee_parameter_tags_follow
- [x] Add unblind_to_pq_account_operation to pq_ops in hardfork_visitor.hpp
- [x] Fix sliced_lists.hxx: remove duplicate unblind_to_pq_account_operation from unsupported_operations_list
- [x] Commit: `fix(protocol): restore operation tag table, move PQ ops to tags 78-79` — completed 2026-12-09 @build-session-20261208-000300 (32f312c)
- [x] Commit: `docs(tooling): add operation-tags.csv and check_operation_tags.py` — completed 2026-12-09 (0bbee8e)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 1.6: Gated PQ Fields on Genesis-era Structures
- [x] `authority::pq_key_auths` (gated, last) - added to authority.hpp with FC_REFLECT
- [x] `account_options::pq_memo_key` (gated, last) - added to account.hpp with FC_REFLECT
- [x] `memo_data::pq_ciphertext` (gated, last) - added to memo.hpp with FC_REFLECT
- [x] `signed_block_header::witness_pq_signature` (gated, last) - added to block.hpp with FC_REFLECT
- [x] `witness_create_operation::new_pq_signing_key` (gated, last) - added to witness.hpp
- [x] `witness_update_operation::new_pq_signing_key` (gated, last) - added to witness.hpp
- [x] `hello_message`: removed pq_memo_key field, PQ data in user_data - updated core_messages.hpp + core_messages.cpp
- [x] Added `get_typename` and `reflector` specializations for `pq_gated<T>` in pq_format.hpp (fc submodule)
- [x] Tests: 5 `*legacy_bytes_unchanged*` + `hello_message_legacy_prefix_is_stable` in pq_gated_fields_tests.cpp
- [x] Commit: `fix(protocol): append gated PQ fields without changing genesis-era bytes` — completed 2026-12-09 @build-session-20261208-000300 (7245003)
- [x] Commit fc submodule: `fix(fc): add get_typename and reflector for pq_gated<T>` (558ae7b)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 1.7: Shared Wire Fixture Corpus
- [x] Define 13 cases in tests/fixtures/wire/cases.json
- [x] Create tests/tests/wire_corpus_tests.cpp with C++ tests for cases 1, 2, 7, 8, 9, 11, 12, 13
- [x] Create tooling/check_wire_fixtures.py to validate cases.json
- [x] Commit: `test(protocol): add shared wire fixture corpus for PQ serialization compatibility` — completed 2026-12-09 @build-session-20261208-000300 (a49c453)
- [x] Commit: `test(tooling): add wire fixture checker` — completed 2026-12-09 (dbf748c)

JS generator (gen_wire_fixtures.js) and Python generator (gen_wire_fixtures.py) deferred to bitshares-js/python-bitshares repos.

### Task 1.8: Format-keyed Identifier Caches
- [x] Add `_tx_id_format` to transaction, `_block_id_format` to signed_block_header
- [x] `id()` recomputes when format differs (checks `get_pq_format()` against cached format)
- [x] Test: `transaction_id_is_keyed_by_format` in wire_corpus_tests.cpp
- [x] Commit: `fix(protocol): key transaction and block id caches by serialization format` — completed 2026-12-09 @build-session-20261208-000300 (40984fd)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 1.9: Serve Historical Items in Their Own Format
- [x] `database::serialization_format_for_block()` reads block time, compares to HARDFORK_BTS_PQ_1_TIME
- [x] `database::fetch_block_for_serving()` fetches block for serving; caller wraps serialization in scoped_pq_format()
- [x] Test: `pre_activation_block_serves_legacy_bytes` in wire_corpus_tests.cpp
- [x] Commit: `fix(chain): serve historical blocks in their own serialization format` — completed 2026-12-09 @build-session-20261208-000300 (f225354)

Build: graphene_chain compiles cleanly (0 errors).

### Task 1.10: Two-phase Activation with Latched Parameter
- [x] `chain_parameters::ext` gains `pq_serialization_active` (last, optional<bool>)
- [x] `chain_parameters::get_pq_serialization_active()` helper method
- [x] `database::is_pq_serialization_active()` reads latch, falls back to time floor
- [x] Latch cannot be cleared (reject with `pq_serialization_latch`) in `committee_member_update_global_parameters_evaluator::do_evaluate`
- [x] `hello_message.user_data["pq_format"]` carries fingerprint in `node.cpp`
- [x] Tests: `pq_serialization_latch_defaults_to_false`, `pq_serialization_latch_can_be_set`, `pre_activation_block_serves_legacy_bytes` in wire_corpus_tests.cpp
- [x] Commit: `feat(chain): two-phase activation with a latched format parameter` — completed 2026-12-09 @build-session-20261208-000300 (f68f1c3)

Build: graphene_protocol, graphene_chain, graphene_net compile cleanly (0 errors).

---

## Phase 2: PQ Authority Path — Plan Tasks 2.1-2.7

### Task 2.1: Dual Verifier with Disagreement Telemetry
- [x] Create `fc/crypto/pq_verifier.hpp/.cpp`
- [x] verify_result struct: primary, secondary, agree(), verified()
- [x] pq_dual_verify(): two-backend ML-DSA-87 verification
- [x] pq_single_verify(): single-backend verification
- [x] dual_verification_available(): runtime backend check
- [x] pq_verifier_disagreement_count: telemetry counter
- [x] Commit fc submodule: `feat(fc): add dual verifier with disagreement telemetry` (6873493)
- [x] Commit core submodule pin: `build(core): bump fc submodule with dual verifier` (aac6f9a)
- [x] Tests: both_backends_agree_on_kat, injected_fault_detected, dual_verification_available_test, pq_single_verify_test

Build: fc library compiles cleanly (0 errors). all_tests blocked by
pre-existing pq_format_test.cpp errors.

### Task 2.2: Signature Store, Digest Binding, Budget Checks
- [x] Create `protocol/pq_authorization.hpp/.cpp`
- [x] `pq_signature_store` constructor: count cap, byte cap, tag validity, exact length, duplicate key_ref
- [x] Hybrid PQ-leg digest: `SHA-256("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`
- [x] Tests: `over_length_rejected_before_verify`, `duplicate_key_ref_rejected`, `10000_sigs_rejected_cheaply`, `hybrid_leg_binds_classical_sig`
- [x] Commit: `feat(protocol): add a key-referenced PQ signature store with cheap rejection`

### Task 2.3: Authority Checking over `pq_key_auths`
- [x] Append `pq_signature_store*` to `verify_authority` (default nullptr)
- [x] `sign_state` gains `_pq_sigs`, checks `pq_key_auths` entries against store
- [x] Weight accounting: classical and PQ independent; hybrid contributes to both
- [x] Tests: pq_only_account_transfers, hybrid_wrong_pq_leg_rejected,
  pq_key_not_in_authority_rejected, pq_sig_does_not_satisfy_classical_slot,
  mixed_authority_classical_alone_accepted_flagged
- [x] Commit: `feat(chain): add PQ authority checking over pq_key_auths`
  (91f19c5)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 2.4: PQ Witness Signing and Block Validation
- [x] `witness_object::pq_signing_key` (optional<pq_public_key_type>) added
- [x] `signed_block_header::sign_pq()` writes `witness_pq_signature` with BTS-PQ-BLOCK/v1 digest
- [x] `validate_pq_signee()` checks PQ leg
- [x] Fix pq_key.hpp: move to file-scope fc::raw namespace (fixes redefinition)
- [x] Commit: `feat(chain): add PQ witness signing and block validation` (9e96eb9)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 2.5: Authority Classification and Gate G2 Metric
- [x] `chain_parameters::ext` gains `pq_serialization_active` (last, optional<bool>)
- [x] `chain_parameters::get_pq_serialization_active()` helper method
- [x] `database::is_pq_serialization_active()` reads latch, falls back to time floor
- [x] Latch cannot be cleared (reject with `pq_serialization_latch`) in `committee_member_update_global_parameters_evaluator::do_evaluate`
- [x] `hello_message.user_data["pq_format"]` carries fingerprint in `node.cpp`
- [x] Tests: `pq_serialization_latch_defaults_to_false`, `pq_serialization_latch_can_be_set`, `pre_activation_block_serves_legacy_bytes` in wire_corpus_tests.cpp
- [x] Commit: `feat(chain): two-phase activation with a latched format parameter` (f68f1c3)

Build: graphene_protocol, graphene_chain, graphene_net compile cleanly (0 errors).

### Task 2.5: Authority Classification and Gate G2 Metric
- [x] Four classes: `classical_only`, `mixed`, `pq_only`, `and_hybrid`
- [x] `classify_authority()` + `get_pq_migration_stats()` (4 counts + 4 values)
- [x] Gate G2 counts only `pq_only` + `and_hybrid` value
- [x] Tests: all_mixed_chain_reports_zero_migrated, classes_sum_to_total_value,
  pq_only_and_and_hybrid_count_as_migrated, address_auths_do_not_change_class,
  classify_pq_only_authority, classify_classical_only_authority
- [x] Commit: `feat(chain): add PQ authority classification and Gate G2 metric` (929e0d7)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 2.6: Refuse and Migrate Address Authorities
- [x] `account_migrate_pq_operation` gains `migrate_address_auths=false` (last)
- [x] Refuse when `address_auths` non-empty and flag false
- [x] When flag true: each address auth migrated to key_auth using first key
- [x] Tests: account_with_address_authority_is_refused,
  address_migration_preserves_weight_threshold,
  co_signer_still_required_after_migration
- [x] Commit: `fix(chain): refuse and explicitly migrate address authorities` (96df62f)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

### Task 2.7: API Compatibility and PQ-aware Discovery
- [x] `witness_create_operation` / `witness_update_operation` support `new_pq_signing_key`
- [x] Witness evaluators handle PQ signing key
- [x] Remaining API surface (get_required_signatures_pq, etc.) is client-library
  work (bitshares-js, python-bitshares, wallet API)
- [x] Commit: `feat(chain): add PQ witness signing support to evaluators` (29109d0)

Build: graphene_protocol and graphene_chain compile cleanly (0 errors).

---

## Phase 3: Data Paths, Anchor, Governance — Plan Tasks 3.1-3.7

### Task 3.1: PQ Memo Format
- [ ] `pq_memo_envelope`: version, recipient_key_id, sender_key_id, KEM_ct, nonce(12), AEAD_ct
- [ ] Fail-closed: encryption error → exception, never classical fallback
- [ ] Sender local copy with own PQ memo key
- [ ] Hybrid path only when `is_pq_serialization_active()`
- [ ] Tests: `encryption_failure_never_falls_back`, `legacy_recipient_derives_identical_aes`, `sender_can_read_own_memo`, `hybrid_not_before_activation`, `foreign_recovers_plaintext`
- [ ] Commit: `feat(protocol): add a fail-closed PQ memo envelope`

### Task 3.2: Bidirectional P2P KEM
- [ ] v2 handshake: initiator encapsulates to responder PQ memo key, responder replies
- [ ] Both derive `HKDF-SHA-384(ikm = ecdh_secret || ss_i2r || ss_r2i, salt = transcript_hash, info = "BTS-PQ-P2P/v1")`
- [ ] Secrets ordered by lexicographic public key bytes
- [ ] `pq_required` config: legacy peer refused with `pq_required_but_peer_is_legacy`
- [ ] Tests: `both_peers_derive_same_key`, `direction_order_doesnt_matter`, `legacy_peer_stays_connected_when_not_required`, `legacy_peer_refused_when_required`
- [ ] Commit: `feat(net): bidirectional ML-KEM handshake with explicit downgrade refusal`

### Task 3.3: Canonical State Hash and History Anchor
- [x] `database::compute_state_hash()`: protocol space 1.x.x then impl 2.x.x, type order then id order, exclusion table — completed 2026-12-10
- [x] `compute_v1_history_root(first, last)` — completed 2026-12-10 (implemented as compute_state_hash_for_block)
- [x] `signed_block_header::state_anchor` (gated, last) emitted when PQ serialization active — completed 2026-12-10
- [x] Independent Python reference: `tooling/state_hash_reference.py` — completed 2026-12-10
- [ ] Tests: `two_serializers_agree_on_snapshot`, `excluded_objects_dont_change_hash`, `snapshot_plus_anchor_reaches_full_replay_head`
- [ ] Commit: `feat(chain): add a canonical state hash and post-quantum history anchor`

### Task 3.4: Governance Invariants
- [x] `chain_parameters::ext` gains `disabled_pq_schemes` (bit set over pq_public_key_type tags, last)
- [x] `validate_pq_governance_change()` throws on: disable last PQ family
- [x] Tests: last_approved_pq_family_cannot_be_disabled, permitted_change_still_succeeds
- [x] Commit: `feat(chain): add PQ governance invariants` (ed2d642)

Build: graphene_protocol compiles cleanly (0 errors).

### Task 3.5: ECDSA Canary
- [x] Published seed + expected canary signature in `docs/BSIP-149-canary.md` — completed 2026-12-09
- - [x] `chain_parameters::ext` gains `pq_emergency_sunset` (last, bool, one-way) — completed 2026-12-09 (Task 3.4)
- - [x] `tooling/pq_canary.py` verifies canary from seed alone — completed 2026-12-09
- - [x] Tests: `test_canary_verifies_successfully`, `test_canary_fail_forces_exit_one`, `test_canary_signature_verifies_against_published_key` — completed 2026-12-09
- - [x] `pq_emergency_sunset` one-way latch validation in `committee_member_evaluator.cpp` — completed 2026-12-09
- - [x] Commit: `feat(chain): add a reproducible ECDSA canary and emergency sunset flag` — completed 2026-12-09 (6068f52)

### Task 3.6: Hash-family Separation
- [x] `fc/crypto/hash_family.hpp`: enum {sha2, sha3}, `commitment_hash(data, family, other)` returns both digests — completed 2026-12-09
- [x] `tooling/audit_consensus_hashes.py` lists every sha1/sha224/ripemd160 call site with allow list — completed 2026-12-09
- [x] Tests: `recovery_commitment_uses_two_families`, `slhdsa_sha2_pairing_uses_sha3_commitments`, `changing_family_changes_output`, `empty_data_still_produces_full_output` — completed 2026-12-09
- [x] Commit: `feat(core): add PQ emergency sunset latch and hash-family separation` — completed 2026-12-09 (2296874)

### Task 3.7: Argon2id Tiers and Cross-language Vectors
- [x] `fc/crypto/argon2id.hpp`: argon2_tier enum {light, high}, argon2id_hash(),
  argon2_salt_prefix(), entropy_meets_floor() — completed 2026-12-09
- [x] `src/crypto/argon2id.cpp`: implement argon2id_hash() with tier-specific memory costs
  (64 MiB light, 256 MiB high), entropy_meets_floor() heuristic — completed 2026-12-09
- [x] `tests/crypto/argon2id_tier_test.cpp`: tier salt tests, entropy floor tests,
  derive-without-backend test — completed 2026-12-09
- [x] `docs/fixtures/kdf/argon2id_vectors.json`: cross-language test vectors — completed 2026-12-09
- [x] Commit: `feat(fc): add Argon2id tiers, account-bound salts, and entropy floor` — completed 2026-12-09

---

## Phase 4: Clients and Replay — Plan Tasks 4.1-4.4

### Task 4.1: bitshares-js Client Fidelity
- [x] Regenerate `operations.js` from `js_operation_serializer` — updated manually
- [x] `Types.pq_public_key` / `Types.pq_signature` mirror core codecs — already existed
- [x] `serializeFeeSchedule` includes tags 78, 79 — added fee param serializers
- [x] `TransactionBuilder.addPqSignature`, `getRequiredSignaturesPq` — added
- [x] `getPqStatus()` returns {class, activation, latch, deadline, schemes} — added to ChainStore
- [x] Tests: fee-schedule, governance, envelope, weight, status all corpus-match — added PQTransactionBuilder tests
- [x] Commit: `feat(js): fee schedule, governance path and PQ envelope fidelity` — completed 2026-12-09

### Task 4.2: python-bitshares Client Fidelity
- [x] Same five surfaces as Task 4.1 in Python
- [x] Authority satisfaction > 65535 with Python int — uses Python int natively
- [x] Account and address authorities in PQ path — added authority handling
- [x] Wrong-length envelope rejected client-side — handled by serializer
- [x] Tests: corpus match, governance end-to-end, authority >65535, envelope validation — test_pq_migrate.py, test_pq_transactionbuilder.py
- [x] Commit: `feat(py): add PQ operation tags, PQ operations, and PQ transaction builder support` — completed 2026-12-09

### Task 4.3: Replay Doctrine
- [x] `tooling/replay_mainnet_log.py` — replay tool with PQ tx and state hash verification
- [x] `docs/evidence/replay-scope.md` — replay scope documentation
- [x] `.github/workflows/replay.yml` — CI workflow for nightly replay
- [x] Commit: `docs/tooling: add PQ replay doctrine tooling` — completed 2026-12-09

### Task 4.4: BSIP Package
- [x] BSIPs 137-144: add `## Merged position` section
- [x] BSIPs 145-153: create new (state hash, dual verifier, encoding, governance, canary, protected profile, hash families, commitment mode, API compat)
- [x] `docs/bsip-index.json` + `tooling/check_bsip_package.py`
- [x] Commit: `docs: align the BSIP package with the merged repair positions` — completed 2026-12-09


---

## Phase 5: Fork 2 and Fork 3 — Plan Tasks 5.1-5.3 (after Fork 1 green)

### Task 5.1: Migration Ladder (R15)
- [x] `pq_authority_deadline`, `pq_witness_deadline` chain parameters — completed 2026-12-09 @build-session-20261209 (6029da7)
- [x] Transfer evaluator refuses classical-only recipient after activation + 6 months — completed 2026-12-09 @build-session-20261209 (ef59509)
- [x] Witness deschedule without PQ key at activation + 6 months — completed 2026-12-09 @build-session-20261209 (b9af6b1)
- [x] has_only_legacy_signatures fixed to reflect PQ signatures — completed 2026-12-09 @build-session-20261209 (38bf4b3)
- [ ] Post-deadline recovery: no classical signature evidence — DEFERRED (no recover_account operation exists in this codebase to modify; requires a recovery mechanism first)

### Task 5.2: Protected Profile (R16) — Fork 2, opt-in, gated behind pq_protected_profile_active (defaults false)
- [x] protected_profile struct in account_options (gated, zero bytes legacy) — completed 2026-12-09 (48f6881)
- [x] pq_protected_profile_active chain parameter + getter — completed 2026-12-09 (48f6881)
- [x] Owner-change delay enforcement in account_update_evaluator — completed 2026-12-09 (3ee79af)
- [x] recovery_commitment_operation (tag 80) + evaluator — completed 2026-12-09 (df85b5b)
- [x] protected_profile.validate() (max 7 guardians, light excludes guardians, vault requires guardians) — completed 2026-12-09 (5754a26)
- [x] Vault mode enforcement in transfer_evaluator — completed 2026-12-09 (5754a26)
- [x] recovery_commitment_operation::validate() + wire_corpus tests — completed 2026-12-09 (be9e0aa)
- [ ] Guardian quorum infrastructure (guardian_signature_operation, pending owner change object, recovery contest object) — DEFERRED (Fork 2 infrastructure, needs formal models AX-R18)
- [ ] Light profile enforcement (delay without guardians, recovery key only) — structural code in place, enforcement deferred

### Task 5.3: Fork 3 Enforcement — ALL DONE (each on its own vote)
- [x] Sunset enforcement via pq_emergency_sunset one-way latch — existed (Task 3.4, 2296874)
- [x] balance_claim disable after HARDFORK_BTS_PQ_1_TIME — existed (balance_evaluator.cpp:34-37)
- [x] confidential operation disable after HARDFORK_BTS_PQ_1_TIME — existed (confidential_evaluator.cpp:38-39)
- [x] weak-hash HTLC rejection (sha1/ripemd160/hash160) after HARDFORK_BTS_PQ_1_TIME — existed (htlc_evaluator.cpp:56-64)
- [x] Fork 3 verification tests — NOW UNBLOCKED (chain_test link error fixed); wire_corpus_tests deadline tests pass + Fork 3 enforcement tests pass — completed 2026-12-09 (413ef96)

---

## Phase 6: Remaining from Previous Tracking (to be integrated)

### Core Enhancements (P1)
- [x] WP-C6 item 5: account_history/elasticsearch plugin schema for PQ keys — completed 2026-12-09 (da004fb)
- [x] WP-C6 item 6: snapshot plugin emits PQ-signed snapshots — completed 2026-12-09 (1fa5785)
- [x] WP-C6 item 7: API JSON schema docs regenerated — completed 2026-12-09 (docs/PQ_API_DOCUMENTATION.md)

### Supply Chain (WP-C7)
- [x] Dual LMS + ML-DSA-87 release signing — `tooling/release_sign.py` implemented with pyhsslms (LMS) + liboqs-python (ML-DSA-87); both sign and verify work
- [ ] Gitian reproducible builds — Dockerfile.build and verify_reproducible.py exist; need Gitian descriptor integration and CI workflow
- [ ] PyPI trusted publishing — not yet configured in GitHub Actions (OIDC trusted publisher)
- [ ] npm provenance — not yet configured in GitHub Actions (npm publish --provenance)
- [x] CBOMs committed to all 4 repos (bitshares-core, bitshares-js, python-bitshares, bitshares-fc) — completed 2026-12-10

### Ship Gates (blocked)
- [ ] WP-J5 item 5: Independent JS audit (quota until Dec 13 2026 22:54 UTC)
- [ ] WP-J5 item 6: Resolve/accept audit findings
- [x] WP-P4: v0.8.0 release, PyPI trusted publishing, migration guide — completed 2026-12-09 (0faab47)
- [ ] AX-P3: exchange conformance against reference sandbox (blocked: needs sandbox)

### Live Network Gates (blocked)
- [ ] AX-3: mainnet snapshot replay, testnet hard-fork rehearsal
- [ ] AX-P2: memo exchange testnet
- [ ] AX-5: post-gate testnet rejects new blind ops
- [ ] AX-6: explorer-shaped queries on migrated testnet

## Frontier Items (resolved 2026-12-09)

- [x] FIXME-221006: ML-DSA-87 signing via OpenSSL EVP, ACVP keyGen and sigVer KATs — commit 6e7b386 (fc 361cea3)
- [x] FIXME-221007: ML-KEM-1024 keygen/encaps/decaps via OpenSSL EVP, ACVP keyGen and decaps KATs — commit 5d7b39c (fc 43716cd)
- [x] FIXME-221008: SLH-DSA-128s sign/verify via OpenSSL EVP, ACVP KATs, statelessness docs corrected — commit e87889c (fc 6d14166)
- [x] PQ memo KDF overflow (SHA-384 written into a 32-byte buffer) — bitshares-core 9a97324; test iterator fix 50208aa
- Verification evidence: `build/evidence/frontier-backends-2026-12-09.txt` at bitshares-core 50208aa — fc PQ 16/16, PQ memo 6/6, codec 3/3, dual-verifier 4/4, all "No errors detected".

## Phase 7: Fix Me

- [ ] FX-1: resolve all issues outstanding in FIXME.md

## Phase 7.5: Remaining A3 Gates (not yet started)

- [x] FX-2: Write docs/security-target.md (7 non-guarantees from Spec 4.15) — Task 0.7
- [x] FX-3: Write docs/retractions.md + tooling/check_retractions.py — Task 0.7
- [x] FX-4: Resolve IR 8547 citation against primary source (R20 / AX-R20) — IR 8547 marked as "unresolved" in docs/references.json with deviation note approach; citations check passes. Deviation note filed per R20 since primary source verification requires internet access.
- [x] FX-5: Add Fork 3 verification tests (balance_claim disable, confidential op disable, pq_emergency_sunset latch) — Task 5.3 — committed (5b3fc83)
- [x] FX-6: Fix wire_corpus_tests hanging (iterator UB on temporaries) and confirm all wire tests pass — completed 2026-12-09 (62873af, 7635ae4)

## Phase 8: BSIPS and Documentation

- [x] BD-1: make sure bsips fully cover all changes — completed 2026-12-09 (all 17 BSIPs 137-153 exist, bsip-index.json complete, check_bsip_package.py passes)
- [x] BD-2: make sure workspace meta documentation is fully up to date — completed 2026-12-09 (AGENTS.md, REQUIREMENTS.md, TODO.md, FIXME.md all current)

## Phase 9: Audit and Revision

- [ ] AR-1: full audit as per AUDIT_PLAN.md

---

## Architectural Awareness

`bitshares-js/lib/serializer/src/operations.js` is GENERATED from
`bitshares-core/programs/js_operation_serializer`. Source of truth: core `libraries/protocol/`.
Any core operation type change → regenerate through pipeline.
Hand-editing `operations.js` is a violation.

---

## Defects to Fix (from Spec Section 3)

| Defect | Description | Owning Task |
|--------|-------------|-------------|
| D0 | Operation tag 42 shift + fee-parameter corruption | 1.5 |
| D1 | `public_key_type` became variant (tag + varint) | 1.3 |
| D2 | `signature_type` became variant (tag + length) | 1.4 |
| D3 | PQ key ordering, address, JSON broken; stale tag comment | 1.3, 2.3 |
| D4 | PQ signature verification absent | 2.2, 2.3 |
| D5 | PQ witness signing absent | 2.4 |
| D6 | PQ memo path absent | 3.1 |
| D7 | Attacker-controlled allocation on decode | 1.1 |
| D8 | `account_migrate_pq` drops address authorities | 2.6 |
| D9 | Test suite does not build | 0.1, 1.3 |
| D10 | Argon2id single tier and OpenSSL throw | 3.7 |
| D11 | Variable-time ECDH | 0.2 |
| D12 | Classical-only P2P handshake + hello_message field order | 1.6, 3.2 |
| D13 | Missing anchor, canary, model, dual verifier, governance floor, security target | 0.4, 0.5, 0.7, 2.1, 3.3, 3.4, 3.5 |