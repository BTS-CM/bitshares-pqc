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
Workspace HEAD: `41dbd1c` (py/pq2-bitshares) + `c01d75b` (core/pq2-protocol) + `932d444` (docs/spec/plan hardening)
Background build: witness_node builds successfully with system toolchain (gcc 14.2, Boost 1.83, OpenSSL 3.5.10, FC_PQ_IMPL=openssl).
Subagents dispatched: 11 total — 7 completed, 3 rate-limited, 2 running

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
- [ ] Record tool versions (g++ 13+, cmake 3.16+, OpenSSL 3.5+, Node 20/22, Python 3.11)
- [ ] Record git tree and submodule status
- [ ] Record binary presence (witness_node, chain_test)
- [ ] Save to build/preflight.txt (gitignored)
- [ ] Report any version below floor; stop if critical

### Task 0.1: Restore Test Build (wallet.hpp ambiguity)
- [ ] Fix `fc::optional` ambiguity in `libraries/wallet/include/graphene/wallet/wallet.hpp:78,192,287,1104`
- [ ] Verify chain_test builds (operation_printer.cpp errors remain until Task 1.3)
- [ ] Commit: `fix(wallet): qualify fc::optional to restore the test build`

### Task 0.2: Constant-time Legacy ECDH
- [ ] Capture 8 fixed ECDH vectors → `libraries/fc/tests/crypto/ecdh_ct_vectors.hpp`
- [ ] Write failing test: `ecdh_ct_matches_legacy_vectors`
- [ ] Replace `secp256k1_ec_pubkey_tweak_mul` with constant-time ecmult (fixed window)
- [ ] Verify 8 vectors + 500 random pairs match exactly
- [ ] Add dudect timing test (manual, nightly)
- [ ] Commit: `fix(fc): make secp256k1 ECDH constant-time without changing its output`

### Task 0.3: Fail CI on Unpublished Submodule Pin
- [ ] Write `tooling/check_submodule_pins.py` + test
- [ ] Wire into `.github/workflows/pin-check.yml`
- [ ] Record blocker in FIXME.md if current pin unpublished
- [ ] Commit: `ci: fail when a submodule pin is not reachable from a published ref`

### Task 0.4: Citation Ledger
- [ ] Create `docs/references.json` with FIPS 203/204/205, SP 800-56C/208/227, CNSA 2.0, IR 8547
- [ ] Write `tooling/check_citations.py` (rejects unresolved-status when citing "final")
- [ ] Run against spec; fix unresolved
- [ ] Commit: `docs: add a citation ledger with an unresolved-status guard`

### Task 0.5: Formal Model Skeleton
- [ ] Create `formal/pq_authority/model.py` (Python BFS)
- [ ] Create `formal/pq_authority/PQAuthority.tla` (TLA+)
- [ ] Property: `NoClassicalOnlySpend` when threshold > classical_weight AND > pq_weight
- [ ] Create `run.sh` cross-check; CI fails on diff
- [ ] Commit: `test(formal): add an authority-satisfaction model with a BFS and TLA+ cross-check`

### Task 0.6: Nightly Assurance Workflow
- [ ] Create `.github/workflows/nightly-pq.yml` (clang-asan, clang-ubsan, KAT, timing, citation)
- [ ] Create `tooling/run_sanitizers.sh` + `tooling/run_pq_kat.sh`
- [ ] Prove fail-closed with `--self-test` flag
- [ ] Commit: `ci: add a fail-closed nightly PQ assurance workflow`

### Task 0.7: Security Target and Retraction Log
- [ ] Write `docs/security-target.md` (7 non-guarantees from Spec 4.15)
- [ ] Write `docs/retractions.md` + `tooling/check_retractions.py`
- [ ] Commit: `docs: publish the security target with a quoted retraction log`

---

## Phase 1: Wire Integrity (Critical Path) — Plan Tasks 1.1-1.10

### Task 1.1: Exact-size PQ Codecs
- [ ] Create `fc/io/pq_codec.hpp` with pack/unpack/pack_size for all PQ types
- [ ] Remove `FC_REFLECT` from PQ value types
- [ ] SLH-DSA reads parameter-set byte first, then exact size
- [ ] Add libFuzzer target `pq_codec_fuzz.cpp` (1M iterations ASan+UBSan)
- [ ] Tests: `pq_codec_has_no_length_prefix`, `rejects_truncated`, `round_trips`, `reencoding_identity`
- [ ] Commit: `fix(fc): exact-size canonical codecs for PQ key and signature types`

### Task 1.2: Format Gate with Zero-byte Legacy Emission
- [ ] Create `fc/io/pq_format.hpp` + `pq_format.cpp` (thread_local format)
- [ ] Implement `pq_gated<T>`, `scoped_pq_format`, `unpack_canonical_unsigned_int`
- [ ] Include `pq_format.hpp` at END of `raw.hpp` (after `fc::raw` braces)
- [ ] Tests: `legacy_emits_zero_bytes`, `current_emits_value`, `scope_restores`, `thread_local`, `overlong_varint_rejected`
- [ ] Commit: `feat(fc): add format-gated serialization with zero-byte legacy emission`

### Task 1.3: Restore `public_key_type`, Add `pq_public_key_type`
- [ ] Restore `types.hpp` `public_key_type` from commit `28b4bd51` (33-byte wrapper)
- [ ] Create `pq_key.hpp`/`pq_key.cpp`: tags 0=ML-DSA-87, 1=ML-DSA-65(reserved), 2=SLH-DSA, 3=SHA-256 commitment
- [ ] Hand-written pack/unpack/pack_size (no variant, no varint length)
- [ ] Base58 BTSMLD prefix, SHA-384-truncated checksum
- [ ] Include `pq_key.hpp` from `types.hpp` after legacy declarations
- [ ] Tests: `legacy_public_key_is_33_bytes`, `pq_public_key_wire_size`, `orders_by_tag_then_bytes`, `base58_round_trips`
- [ ] Commit: `fix(protocol): restore legacy public_key_type and add pq_public_key_type`

### Task 1.4: Restore `signature_type`, Add `pq_signature_type`
- [ ] Restore `signature_type` as 65-byte compact secp256k1
- [ ] Create `pq_signature.hpp`/`pq_signature.cpp`: envelope {tag, key_ref(32B), sig_bytes}
- [ ] Tags: 0=ML-DSA-87(4627), 1=ML-DSA-65(3309,reserved), 2=SLH-DSA, 3=Hybrid(4692)
- [ ] Tests: `legacy_signature_is_65_bytes`, `pq_signature_envelope_structure`, `wrong_length_rejected`
- [ ] Commit: `fix(protocol): restore legacy signature_type and add pq_signature_type`

### Task 1.5: Restore Operation and Fee-parameter Tag Tables
- [ ] Generate `docs/operation-tags.csv` from commit `28b4bd51` (tags 0-77)
- [ ] Move `unblind_to_pq_account_operation` to tag 78, `account_migrate_pq_operation` to tag 79
- [ ] Write `tooling/check_operation_tags.py` + test `operation_tags_are_append_only` + `fee_parameter_tags_follow`
- [ ] Commit: `fix(protocol): move new operations to the end of the tag table`

### Task 1.6: Gated PQ Fields on Genesis-era Structures
- [ ] `authority::pq_key_auths` (gated, last)
- [ ] `account_options::pq_memo_key` (gated, last)
- [ ] `memo_data::pq_ciphertext` (gated, last)
- [ ] `signed_block_header::witness_pq_signature` (gated, last)
- [ ] `witness_create/update_operation::new_pq_signing_key` (gated, last)
- [ ] `hello_message`: restore upstream field order, PQ data in `user_data`
- [ ] Tests: 5 `*legacy_bytes_unchanged*` + `hello_message_legacy_prefix_is_stable`
- [ ] Commit: `fix(protocol): append gated PQ fields without changing genesis-era bytes`

### Task 1.7: Shared Wire Fixture Corpus
- [ ] Define 13 cases in `tests/fixtures/wire/cases.json`
- [ ] JS generator (`gen_wire_fixtures.js`) + Python generator (`gen_wire_fixtures.py`) for classical cases
- [ ] C++ generator for new ops (after Task 1.5)
- [ ] `tooling/check_wire_fixtures.py` + C++ test `wire_corpus_matches`
- [ ] Commit: `test(protocol): add a shared legacy wire fixture corpus`

### Task 1.8: Format-keyed Identifier Caches
- [ ] Add `_tx_id_format`, `_block_id_format` to transaction/block header
- [ ] `id()` recomputes when format differs
- [ ] Test: `transaction_id_is_keyed_by_format`
- [ ] Commit: `fix(protocol): key transaction and block id caches by serialization format`

### Task 1.9: Serve Historical Items in Their Own Format
- [ ] `database::serialization_format_for_block()` reads activation block from chain state
- [ ] `fetch_block_for_serving()` wraps in `scoped_pq_format()`
- [ ] All `get_item` paths use serving function
- [ ] Test: `pre_activation_block_serves_legacy_bytes`
- [ ] Commit: `fix(chain): serve historical blocks and transactions in their recorded format`

### Task 1.10: Two-phase Activation with Latched Parameter
- [ ] `chain_parameters::ext` gains `pq_serialization_active` (last, optional<bool>)
- [ ] `database::is_pq_serialization_active()` reads latch, falls back to time floor
- [ ] Latch cannot be cleared (reject with `pq_serialization_latch`)
- [ ] `hello_message.user_data["pq_format"]` carries fingerprint
- [ ] Tests: `committee_cannot_clear_the_latch`, `unset_before_floor_stays_legacy`, `activation_window_serves_legacy`, `mismatched_fingerprint_explicit`
- [ ] Commit: `feat(chain): two-phase activation with a latched format parameter`

---

## Phase 2: PQ Authority Path — Plan Tasks 2.1-2.7

### Task 2.1: Dual Verifier with Disagreement Telemetry
- [ ] Create `fc/crypto/pq_verifier.hpp/.cpp`
- [ ] Two backends: vendored C (primary) + OpenSSL 3.5/AWS-LC (secondary)
- [ ] `verify_result {primary, secondary, agree()}`, counter, `dual_verification_available()`
- [ ] Compile flag `FC_PQ_REQUIRE_DUAL_VERIFIER`; witness_node refuses blocks without dual
- [ ] Tests: `both_backends_agree_on_kat`, `injected_fault_detected`, `consensus_build_requires_two_backends`
- [ ] Commit: `feat(fc): verify PQ signatures with two independent backends and count disagreements`

### Task 2.2: Signature Store, Digest Binding, Budget Checks
- [ ] Create `protocol/pq_authorization.hpp/.cpp`
- [ ] `pq_signature_store` constructor: count cap, byte cap, tag validity, exact length, duplicate key_ref
- [ ] Hybrid PQ-leg digest: `SHA-256("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`
- [ ] Tests: `over_length_rejected_before_verify`, `duplicate_key_ref_rejected`, `10000_sigs_rejected_cheaply`, `hybrid_leg_binds_classical_sig`
- [ ] Commit: `feat(protocol): add a key-referenced PQ signature store with cheap rejection`

### Task 2.3: Authority Checking over `pq_key_auths`
- [ ] Append `pq_signature_store*` to `verify_authority` (default nullptr)
- [ ] `authority_checker` gains `_pq_sigs`, calls `verify(key)` for each `pq_key_auths` entry
- [ ] Weight accounting: classical and PQ independent; hybrid contributes to both
- [ ] Tests: `pq_only_account_transfers`, `hybrid_wrong_pq_leg_rejected`, `pq_key_not_in_authority_rejected`, `pq_sig_does_not_satisfy_classical_slot`, `mixed_authority_classical_alone_accepted_flagged`
- [ ] Commit: `feat(protocol): verify PQ authorities end to end`

### Task 2.4: PQ Witness Signing and Block Validation
- [ ] `signed_block_header::sign_pq()` writes `witness_pq_signature`
- [ ] `validate_pq_signee()` checks PQ leg
- [ ] `witness_object::pq_signing_key` (optional)
- [ ] `chainbase_schema_version` = 2; v1 fails with `database_requires_replay`
- [ ] Block PQ digest: `SHA-256("BTS-PQ-BLOCK/v1" || chain_id || header_digest || witness_sig || witness_pq_key_id)`
- [ ] Tests: `classically_signed_block_from_pq_witness_rejected`, `pq_signed_block_validates`, `witness_without_pq_key_signs_classically_before_deadline`, `schema_v1_requires_replay`
- [ ] Commit: `feat(chain): sign and validate blocks with a PQ witness key`

### Task 2.5: Authority Classification and Gate G2 Metric
- [ ] Four classes: `classical_only`, `mixed`, `pq_only`, `and_hybrid` (no `pq_capable`)
- [ ] `classify_authority()` + `get_pq_migration_stats()` (4 counts + 4 values)
- [ ] Gate G2 counts only `pq_only` + `and_hybrid` value
- [ ] Tests: `all_mixed_chain_reports_zero_migrated`, `classes_sum_to_total_value`, `pq_only_and_and_hybrid_count_as_migrated`, `address_auths_do_not_change_class`
- [ ] Commit: `feat(chain): classify authorities and report Gate G2 migration value`

### Task 2.6: Refuse and Migrate Address Authorities
- [ ] `account_migrate_pq_operation` gains `migrate_address_auths=false` (last)
- [ ] Refuse when `address_auths` non-empty and flag false (`pq_migration_address_auths_present`)
- [ ] When flag true: each address = derived address of replacement `key_auths`; replacement `address_auths` empty
- [ ] Tests: `account_with_address_authority_is_refused`, `address_migration_preserves_weight_threshold`, `co_signer_still_required_after_migration`
- [ ] Commit: `fix(chain): refuse and explicitly migrate address authorities`

### Task 2.7: API Compatibility and PQ-aware Discovery
- [ ] New methods only: `get_required_signatures_pq`, `get_potential_signatures_pq`, `verify_account_authority_pq`, `create_witness_pq`, `update_witness_pq`
- [ ] `get_required_fees` uses next block format size
- [ ] `broadcast_transaction_with_callback` registers under format-keyed id
- [ ] Wallet weight accumulator uses `uint64_t`
- [ ] `tooling/check_api_arity.py` against `docs/api-baseline.json` (from `28b4bd51`)
- [ ] Tests: `quoted_fee_matches_chain_charge`, `weight_sum_above_65535_no_wrap`, `third_party_discovers_required_pq_keys`
- [ ] Commit: `fix(api): preserve published arity and add PQ-aware discovery methods`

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
- [ ] `database::compute_state_hash()`: protocol space 1.x.x then impl 2.x.x, type order then id order, exclusion table
- [ ] `compute_v1_history_root(first, last)`
- [ ] `signed_block_header::state_anchor` (gated, last) emitted 10 min after activation
- [ ] Independent Python reference: `tooling/state_hash_reference.py`
- [ ] Tests: `two_serializers_agree_on_snapshot`, `excluded_objects_dont_change_hash`, `snapshot_plus_anchor_reaches_full_replay_head`
- [ ] Commit: `feat(chain): add a canonical state hash and post-quantum history anchor`

### Task 3.4: Governance Invariants
- [ ] `chain_parameters::ext` gains `disabled_pq_schemes` (bit set over pq_public_key_type tags, last)
- [ ] `validate_pq_governance_change()` throws on: disable last PQ family, re-enable ECDSA-only after sunset
- [ ] Tests: `last_approved_pq_family_cannot_be_disabled`, `ecdsa_only_cannot_be_reenabled_after_sunset`, `disabling_scheme_does_not_strand_funds`, `permitted_change_still_succeeds`
- [ ] Commit: `feat(chain): enforce crypto-agility floors against parameter votes`

### Task 3.5: ECDSA Canary
- [ ] Published seed + expected canary signature in `docs/BSIP-149-ecdsa-canary.md`
- [ ] `chain_parameters::ext` gains `pq_emergency_sunset` (last, bool, one-way)
- [ ] `tooling/pq_canary.py` reproduces canary from seed alone
- [ ] Tests: `test_canary_reproduced_from_seed`, `emergency_flag_cannot_be_cleared`
- [ ] Commit: `feat(chain): add a reproducible ECDSA canary and emergency sunset flag`

### Task 3.6: Hash-family Separation
- [ ] `fc/crypto/hash_family.hpp`: enum {sha2, sha3}, `commitment_hash(data, family, other)` returns both digests
- [ ] `audit_consensus_hashes.py` lists every sha1/sha224/ripemd160 call site with allow list
- [ ] Tests: `recovery_commitment_uses_two_families`, `slhdsa_sha2_pairing_uses_sha3_commitments`, audit script passes
- [ ] Commit: `feat(protocol): separate hash families for PQ commitments and audit legacy hashes`

### Task 3.7: Argon2id Tiers and Cross-language Vectors
- [ ] Light: 64 MiB, t=3, p=1; High: 256 MiB, t=3, p=1
- [ ] Account-bound salts: `BTS-PQ-LIGHT/v1/<account>`, `BTS-PQ-HIGH/v1/<account>`
- [ ] Entropy floor 80 bits for high tier
- [ ] Vectors in `docs/fixtures/kdf/argon2id_vectors.json` (C++, JS, Python all reproduce)
- [ ] Tests: `light_high_tiers_different_seeds`, `same_password_diff_accounts_diff_seeds`, `weak_password_rejected_high`, `openssl_backend_no_throw`
- [ ] Commit: `feat(fc): add Argon2id tiers, account-bound salts and an entropy floor`

---

## Phase 4: Clients and Replay — Plan Tasks 4.1-4.4

### Task 4.1: bitshares-js Client Fidelity
- [ ] Regenerate `operations.js` from `js_operation_serializer`
- [ ] `Types.pq_public_key` / `Types.pq_signature` mirror core codecs
- [ ] `serializeFeeSchedule` includes tags 78, 79
- [ ] `TransactionBuilder.addPqSignature`, `getRequiredSignaturesPq`
- [ ] Weight accumulator: Number ≤ 2^53, BigInt above
- [ ] `getPqStatus()` returns {class, activation, latch, deadline, schemes}
- [ ] Tests: fee-schedule, governance, envelope, weight, status all corpus-match
- [ ] Commit: `feat(js): fee schedule, governance path and PQ envelope fidelity`

### Task 4.2: python-bitshares Client Fidelity
- [ ] Same five surfaces as Task 4.1 in Python
- [ ] Authority satisfaction > 65535 with Python int
- [ ] Account and address authorities in PQ path
- [ ] Wrong-length envelope rejected client-side
- [ ] Tests: corpus match, governance end-to-end, authority >65535, envelope validation
- [ ] Commit: `feat(py): fee schedule, governance path and PQ envelope fidelity`

### Task 4.3: Replay Doctrine
- [ ] `tooling/replay_mainnet_log.py --log <path> --expect-head <id>`
- [ ] `docs/evidence/replay-scope.md`: block range, node version, build hash, uncovered ops
- [ ] `.github/workflows/replay.yml`
- [ ] Commit: `test(chain): replay a recorded mainnet log and state the coverage limits`

### Task 4.4: BSIP Package
- [ ] BSIPs 137-144: add `## Merged position` section
- [ ] BSIPs 145-153: create new (state hash, dual verifier, encoding, governance, canary, protected profile, hash families, commitment mode, API compat)
- [ ] `docs/bsip-index.json` + `tooling/check_bsip_package.py`
- [ ] Commit: `docs: align the BSIP package with the merged repair positions`

---

## Phase 5: Fork 2 and Fork 3 — Plan Tasks 5.1-5.3 (after Fork 1 green)

### Task 5.1: Migration Ladder (R15)
- [ ] `pq_authority_deadline`, `pq_witness_deadline` chain parameters
- [ ] Transfer evaluator refuses classical-only after activation + 6 months
- [ ] Witness deschedule without PQ key at activation + 6 months
- [ ] Post-deadline recovery: no classical signature evidence

### Task 5.2: Protected Profile (R16)
- [ ] Owner-change delay, recovery commitment with contest freeze
- [ ] Guardian set, vault accounts, light profile

### Task 5.3: Fork 3 Enforcement
- [ ] Sunset enforcement, balance_claim disable, weak-hash HTLC rejection, confidential op disable

---

## Remaining from Previous Tracking (to be integrated)

### Core Enhancements (P1)
- [ ] WP-C6 item 5: account_history/elasticsearch plugin schema for PQ keys
- [ ] WP-C6 item 6: snapshot plugin emits PQ-signed snapshots
- [ ] WP-C6 item 7: API JSON schema docs regenerated

### Ship Gates (blocked)
- [ ] WP-J5 item 5: Independent JS audit (quota until Dec 13 2026 22:54 UTC)
- [ ] WP-J5 item 6: Resolve/accept audit findings
- [ ] WP-P4: v0.8.0 release, PyPI trusted publishing, migration guide
- [ ] AX-P3: exchange conformance against reference sandbox (blocked: needs sandbox)

### Live Network Gates (blocked)
- [ ] AX-3: mainnet snapshot replay, testnet hard-fork rehearsal
- [ ] AX-P2: memo exchange testnet
- [ ] AX-5: post-gate testnet rejects new blind ops
- [ ] AX-6: explorer-shaped queries on migrated testnet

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