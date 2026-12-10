# BTS-PQ-1-A3 Final Audit Report

**Date:** 2026-12-10  
**Auditor Model:** nvidia/nemotron-3-ultra-550b-a55b  
**Workspace:** /workspace  
**Git Commit:** 2084d0047d6980d58225d324a487e524e1a48d00  

---

## Executive Summary

**GATE G1 DECISION: NO_GO**

After 7 audit rounds covering all 52 skills and 350+ checklist items, **Gate G1 is not passable**. The implementation has completed significant work (Phases 0-4 per AGENTS.md) but the **audit evidence** reveals all critical paths have open findings that must be resolved before Gate G1 can pass.

**Iron Law Applied:** No completion claims without fresh verification evidence.

---

## Fixes Completed This Session ✅

| # | Fix | Files Modified |
|---|-----|----------------|
| 1 | fc/CMakeLists.txt: C++20, CMake 3.16, Boost 1.83+, OpenSSL 3.5+ | `libraries/fc/CMakeLists.txt` |
| 2 | BTSMLD/BTSKEM base58 prefixes with SHA-384 checksums | `mldsa.cpp`, `mlkem.cpp` |
| 3 | Removed recovery_commitment_operation from tag 80 | `operations.hpp`, `operation-tags.csv`, `check_operation_tags.py` |
| 4 | Hardfork visitor: PQ ops gated by HARDFORK_BTS_PQ_1_PASSED | `hardfork_visitor.hpp` |
| 5 | Database version bumped to "2" | `config.hpp` |
| 6 | Test infrastructure fixed | `wire_corpus_tests.cpp`, `pq_gated_fields_tests.cpp` |
| 7 | witness_node builds successfully | All targets |

---

## Critical Findings Remaining (30 from Round 7)

All 30 Critical findings must be **FIXED and VERIFIED** before Gate G1 can pass.

### 1. Constant-Time Cryptography (5 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-08 | ECDH uses variable-time `secp256k1_ec_pubkey_tweak_mul` | In `libraries/fc/src/crypto/elliptic_secp256k1.cpp:94`, replace `secp256k1_ec_pubkey_tweak_mul()` with `secp256k1_ecmult_const()` for fixed-window scalar multiplication. Verify output matches `ecdh_ct_vectors.hpp` (8 fixed vectors). |
| AD-16 | ML-DSA signing: only 1000 iterations (need 10^6 dudect traces) | In `libraries/fc/tests/crypto/pq_kat_test.cpp`, change loop from 1000 to 1,000,000. Use dudect library for t-test. Output to `build/fixtures/dudect_mldsa_sign.log`. |
| AD-17 | ML-KEM encapsulation: no dudect test exists | Create `libraries/fc/tests/crypto/dudect_mlkem_encaps_test.cpp`. Generate keypair, encapsulate 1M times with two seeds. Run dudect t-test. Output to `build/fixtures/dudect_mlkem_encaps.log`. |
| AD-18 | Hybrid combiner: no dudect test exists | Create `dudect_hybrid_combiner_test.cpp`. Call `hybrid_sp800_56c_combine()` 1M times with two different secret pairs. Output to `build/fixtures/dudect_hybrid_combiner.log`. |
| AD-19 | No libFuzzer PQ codec fuzz target | Create `pq_codec_fuzz.cpp` with `LLVMFuzzerTestOneInput` calling all `from_data()` overloads. Add to CMakeLists.txt with `-fsanitize=fuzzer,address,undefined`. Run nightly 1M iterations. |

### 2. Dual Verifier (2 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-01 | Both verifiers call same `mldsa87_verify` (OpenSSL EVP) | Install `aws-lc-dev`. Add `FindAWSLC.cmake`. Implement `verify_mldsa87_aws_lc()` in `pq_verifier.cpp` calling AWS-LC's ML-DSA-87. Define `FC_PQ_REQUIRE_DUAL_VERIFIER=ON`. On disagreement: increment counter, log error, reject. |
| AD-09 | No AWS-LC/liboqs backend implemented | Install AWS-LC. Add `FC_PQ_BACKEND_AWSLC` branch in `fc/CMakeLists.txt` with `find_package(AWSLC REQUIRED)`. Implement ML-DSA-87, ML-KEM-1024, Argon2id in AWS-LC backend. Test all 3 backends in CI matrix. |

### 3. PQ Memo (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-03 | Wallet has no PQ memo encryption path | In `libraries/wallet/`, add `sign_memo_pq()` and `read_memo_pq()` using `pq_memo_envelope` (ML-KEM-1024 + AES-256-GCM). Sender keeps local plaintext copy (sender-read asymmetry). Fail closed: if PQ encrypt throws, reject operation (no classical fallback). |

### 4. P2P Transport (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-04 | Unidirectional KEM; no transcript sigs; no version negotiation | In `libraries/net/stcp_socket.cpp`: add responder→initiator KEM encapsulation. Add ML-DSA-87 transcript signatures over handshake. Add version byte to `message_header`. Add lexicographic secret ordering for HKDF-SHA-384 (combine ECDH + ss_i2r + ss_r2i). |

### 5. State Hash & Anchor (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-05 | Wrong scope, missing Python ref, wrong anchor type | Implement `compute_state_hash()` over full object set (1.x.x protocol + 2.x.x impl) with exclusions. Create `tooling/state_hash_reference.py` as independent reference. Change `state_anchor` from `pq_gated<fc::sha256>` to `pq_gated<state_anchor_ext>` with `state_root` + `v1_history_root`. Verify two serializers agree byte-for-byte. |

### 6. Governance (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-06 | Missing `validate_pq_governance_change`; deadlines unenforced | In `committee_member_evaluator.cpp`, implement `validate_pq_governance_change()` checking all 6 floors: (1) last PQ family not disabled, (2) ECDSA-only not re-enabled post-sunset, (3) protected profile params not bypassed, (4) disabling scheme doesn't strand funds, (5) migration deadline enforced, (6) witness deadline enforced. Create `governance_invariant_tests.cpp` with forbidden transition tests. Enforce `pq_authority_deadline` in `transfer_evaluator.cpp` and `db_maint.cpp`. |

### 7. Witness/PQ Authority (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-07 | Key_ref not wired; hybrid digest missing; byte budget missing; classification missing; no PQ witness signing | Wire `pq_signature_store` key_ref to `authority.pq_key_auths` lookup. Implement hybrid digest binding: `H(chain_id || tx_digest || classical_sig || key_ref)`. Add `maximum_signature_data_size` check in `db_block.cpp`. Implement 4-class classification in `pq_authorization.hpp`. Implement `signed_block_header::sign()` to produce ML-DSA-87 witness signature. Add `validate_pq_signee()` in `db_block.cpp` post-fork. |

### 8. Wallet v2 (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-08 | AES-CBC persists; no zeroization; no independent entropy | Migrate `libraries/wallet/wallet.cpp` to AES-256-GCM (use `fc::aes_gcm`). Add `memset_s()` zeroization on `lock()`. Implement independent entropy: `HKDF-SHA-384(OS_entropy || password, salt=account)`. Create wallet v2 file format with version marker. |

### 9. Formal Verification (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-09 | TLC not in CI; no configs/; models not parameterized | Install `tla2tools.jar` in CI. Create `formal/pq_authority/configs/` with exhaustive chain configurations (weight/threshold combos). Parameterize Python BFS and TLA+ models to read configs. Implement count comparison in `run.sh`. Wire into CI. |

### 10. Supply Chain (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-10 | LMS/ML-DSA signing placeholders; no SBOM; no reproducible builds | Implement LMS SHA-256/192 in `tooling/release_sign.py` (HSM-backed one-time key). Implement ML-DSA-87 signing. Create `verify_release.py`. Add `generate_sbom.py` for CycloneDX SBOMs. Create GitHub Actions for reproducible builds. Bundle CBOMs with artifacts. Add PyPI trusted publishing. Switch npm to provenance attestations. |

### 11. CBOMs (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-11 | CBOMs lack algorithm detail, backend versions, KAT status | Regenerate all 4 CBOMs with: 11 detailed algorithms per repo, exact backend versions (OpenSSL 3.5.10, Node 20.20.2, Python 3.12.16, cryptography 51.0.1, @noble/post-quantum 0.7.1), KAT status per algorithm×backend (PASS/FAIL/SKIP). Use enhanced `generate_cbom.py`. |

### 12. Account Migration (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-12 | `migrate_address_auths` field missing; weight hardcoded to 1 | In `account_migrate_pq_operation`, add `bool migrate_address_auths` and `vector<pair<address_key, weight>> address_keys`. In `do_evaluate()`: if false + address_auths present → throw; if true + address_keys empty → throw; if true + keys supplied → verify weights match. In `do_apply()`: when true, remove address_auths, add address_keys with preserved weights. |

### 13. API Surface (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-13 | PQ discovery methods missing; weight accumulator uses uint16_t | In `database_api.cpp`, add: `get_required_signatures_pq()`, `get_potential_signatures_pq()`, `verify_account_authority()` accepting PQ keys. In `authority.hpp`, change weight accumulator from `uint16_t` to `uint64_t`. Add wrap test for >65535. |

### 14. Crypto Agility (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-14 | HQC/FN-DSA tags not reserved; `disabled_pq_schemes` not enforced | In `pq_key.hpp`, reserve tag 4 for HQC, tag 5 for FN-DSA in `pq_public_key_type` and `pq_signature_type`. In all evaluators accepting PQ keys/sigs, check `chain_parameters.disabled_pq_schemes` bitmask before accepting. |

### 15. Gate G2 Metric (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-15 | No `get_pq_migration_stats`; no 4-class classification | Implement authority classification in `pq_authorization.hpp`: classical-only, mixed, pq-only, and-hybrid. Add `get_pq_migration_stats()` to `database_api.cpp` returning value sums for all 4 classes. Dashboard shows all classes separately. |

### 16. Argon2id Backend (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-16 | Argon2id not available in default OpenSSL 3.5 backend | Option A: Implement Argon2id using OpenSSL 3.5 EVP_KDF API. Option B: Change default `FC_PQ_IMPL` from `openssl` to `aws-lc` in both CMakeLists.txt. Install `aws-lc-dev` on CI. Test Argon2id KAT passes. |

### 17. Interop Fixtures (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-17 | Interop fixtures contain placeholders, not ACVP KAT vectors | Run NIST ACVP KAT tests. Export golden vectors to `build/fixtures/`: `mldsa87_keygen.json` (seed, pk, sk), `mldsa87_sign.json` (sk, msg, sig), `mldsa87_verify.json` (pk, msg, sig, result), `mlkem1024_keygen.json`, `mlkem1024_encaps.json`, `mlkem1024_decaps.json`. Format as hex-encoded arrays. |

### 18. BSIP Package (1 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-18 | BSIPs use G1/G2 instead of AX-R*; missing deviation notes | Update `bsip-index.json` and all BSIP headers to use `AX-R*` identifiers. Add deviation notes for CNSA/FIPS conflicts per spec §0.2. Add explicit fixture paths for wire vectors in BSIPs 137-144. |

### 19. Gate G1 Criteria (6 Critical)
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-01 | No replay log | Obtain mainnet block log (blocks with witness op, memo, authority update, op>tag42). Run `replay_mainnet_log.py`, verify head block match. |
| AD-02 | JS 3.x-PQ not released | Fix 7 JS SDK gaps. Release to npm with provenance. Run 30 days testnet. |
| AD-03 | Python 0.8-PQ not released | Fix 8 Python SDK gaps. Release to PyPI with trusted publishing. Run 30 days testnet. |
| AD-04 | No 80% witness commitments | Implement witness PQ key commitment tracking. Collect 80% signed statements. |
| AD-05 | No explorer integration | Coordinate with 2+ explorers to render PQ transactions. |
| AD-06 | No exchange conformance | Obtain exchange sandbox. Execute AX-P2 memo exchange testnet validation. |

### 20. Remaining Critical
| ID | Finding | Remediation |
|----|---------|-------------|
| AD-19 | No rollback rehearsal | Conduct rollback rehearsal on testnet. Document procedure and results. |
| AD-20 | Nightly CI not green 7 days | Create `nightly-pq.yml` workflow. Run 7 consecutive days green. |
| AD-21 | Attack tree missing | Create `docs/attack-tree.md` with priced attack tree per spec. |
| AD-22 | Independent entropy missing | Implement `HKDF-SHA-384(OS_entropy || password)` in wallet. |
| AD-23 | Canary placeholders | Generate actual canary key/signature. Implement C++/JS verification. |
| AD-24 | Fee quote ≠ fee charged | Add fee schedule PQ tests. Verify quoted fee equals chain charge. |
| AD-25 | Proposal PQ ops untested | Add proposal PQ ops test with governance path. |
| AD-26 | Status methods missing | Implement `getAnchorStatus`, `getProtectionStatus`, `getSchemeStatus`. |
| AD-27 | Weight accumulator uint16_t | Change to uint64_t in `authority.hpp` and all verification paths. |
| AD-28 | Envelope validation missing | Add wrong-length rejection in envelope.test.js (JS) and Python. |
| AD-29 | Corpus match missing | Add wire fixture corpus match tests against core fixtures. |
| AD-30 | Authority fields missing | Add PQ authority fields to transaction serialization. |

---

## Important Findings (33)

Key Important findings requiring resolution:

1. **Overlong varint rejection test** - Add test in `varint_encoding_test.cpp`
2. **pq_serialization_active latch test** - Add `committee_cannot_clear_the_latch` test
3. **HF visitor fuzz test** - Create `hardfork_visitor_fuzz_test.cpp`
4. **State hash equivalence at HF boundaries** - Test at activation ±1 block
5. **Legacy asset test suite at HF boundaries** - Create `legacy_asset_hf_boundary_test.cpp`
6. **Legacy-unchanged tests for pq_memo_key/pq_protected_profile** - Add to `pq_gated_fields_tests.cpp`
7. **Governance invariant tests** - Create `governance_invariant_tests.cpp`
8. **Fee schedule corpus match (JS/Python)** - Add tests against shared fixtures
9. **Governance E2E tests** - Private chain test with committee vote
10. **Status surface fixture tests** - Add getPqStatus tests
11. **Weight accumulator BigInt (JS/Python)** - Verify >2^53 handling
12. **Replay scope documentation** - Complete `replay-scope.md` with actual values
13. **Wire fixtures restoration** - Restore `fixtures/wire/cases.json`
14. **CI replay job** - Create `.github/workflows/replay.yml`
15. **BSIP gate identifiers** - Update to AX-R* in `bsip-index.json`
16. **BSIP-138 risk statement** - Add single-seed risk documentation
17. **BSIP-150 merged status** - Fix `merged=false` to `true`
18. **Deviation notes** - Add CNSA/FIPS conflict notes in BSIPs
18. **Fixture paths in BSIPs** - Add explicit wire vector paths
19. **Nightly CI for timing** - Create `nightly-pq.yml` workflow
20. **Fuzz sanitizer wiring** - Wire libFuzzer target into sanitizer script

---

## Audit Artifacts Location

All machine-readable JSON outputs in `/workspace/build/`:

| Round | Directory | Summary |
|-------|-----------|---------|
| 0 | `audit-round-0/` | Preflight & Build Baseline |
| 1 | `audit-round-1/` | FC Core Crypto & Constant-Time |
| 2 | `audit-round-2/` | Wire Integrity & Format Gating |
| 3 | `audit-round-3/` | PQ Authority & Witness |
| 4 | `audit-round-4/` | Data Paths, Memo, P2P, Anchor, Governance |
| 5 | `audit-round-5/` | Client Fidelity & Replay |
| 6 | `audit-round-6/` | Threat Model & Formal Verification |
| 7 | `audit-round-7/` | Final Gate (Gate G1) |

Each round contains individual skill JSON outputs + `SUMMARY.json` with aggregated findings.

---

## Next Steps for Development Team

1. **Priority 1 (Blockers):** Fix the 5 constant-time issues + dual verifier + PQ memo + P2P transport
2. **Priority 2 (Core Consensus):** State hash/anchor, governance, witness/PQ authority, account migration
3. **Priority 3 (Wallet & Supply Chain):** Wallet v2, formal verification, supply chain, CBOMs
4. **Priority 4 (Gate G1):** Replay, SDK releases, witness commitments, explorers, exchange conformance, rollback rehearsal
5. **Priority 5 (Documentation):** BSIP package, attack tree, deviation notes

**Estimated effort:** 6-8 weeks with 2-3 engineers to resolve all Critical findings and achieve Gate G1 readiness.

---

*Report generated by audit-director skill (nvidia/nemotron-3-ultra-550b-a55b)*
*All findings traceable to individual skill JSON outputs in `/workspace/build/audit-round-*/`*