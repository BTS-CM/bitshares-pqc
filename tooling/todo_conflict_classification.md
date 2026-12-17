# TODO conflict classification — 65 open items (all in TODO.md; FIXME.md has 0 open)

## Conflict principle
Two agents must NOT edit the same file in parallel. Core C++ is a single slow build
(chain_test / witness_node / all_tests). JS and Python are independent builds. Formal/
tooling/docs have no build target.

## Group A — Build unblocker (workspace-level; sequential; one agent) — PARTIALLY COMPLETE
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R0-CM-01 | BLOCKED_ON_CREDENTIALS | `.gitmodules` | fc pins commit 05ae2ec7 not on any remote. Push needs GitHub credentials (exit 128). Tracked in FIXME.md |
| R0-BF-01 | COMPLETE (committed) | `CMakeLists.txt`, `libraries/fc/CMakeLists.txt` | Removed hard-coded `OQS_ROOT_DIR`; cache variable + fallback. Commits 99762cc (core), c3514d4 (fc), 9e85127 (gitlink) |
| R0-CM-03 | COMPLETE (committed) | `.github/workflows/build-and-test.ubuntu-release.yml` | OpenSSL 3.5 from source, AWS-LC build step, liboqs step, PQ KAT step. Commit 07f0f51 |

## Group B — Legacy wire format / authority serialization (core: libraries/protocol/) — IN PROGRESS
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R2-LC-01 | IN_PROGRESS (claimed) | `libraries/protocol/include/graphene/protocol/authority.hpp` | Rewrote authority struct: uint32 weight_threshold, weight_type=uint16_t values, single pq_gated field, removed legacy/current split, canonical_to_legacy/legacy_to_canonical removed |
| R2-LC-02 | PENDING | `types.hpp:181` | operator< compares raw key bytes; decision needed: keep raw-byte order (all repos match) or restore address hash |
| R2-LC-04 | PENDING | `authority.hpp`, `types.hpp` | Wire format now matches F.7 pattern with pq_gated field appended |
| R3-API-01 | PENDING | `types.cpp:78-85` | to_variant/from_variant exist for public_key_type; need to verify linked/exported |
| R3-API-02 | PENDING | `authority.hpp:274-276` | FC_REFLECT now uses `weight_threshold` not `_weight_threshold` (fixed by R2-LC-01 rewrite) |

## Group C — Hardfork safety / format selector (core: libraries/chain/) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R2-HF-01 | PENDING | `db_block.cpp:92-113` | serialization_format_for_block moving boundary |
| R2-HF-02 | PENDING | `chain_parameters.cpp` | pq_activation_block_num committee-settable |
| R2-HF-03 | PENDING | `db_block.cpp` | compute_state_hash per-block O(state) |
| Qwen C1 | PENDING | `database.cpp` | is_pq_serialization_active time-floor fallback |
| Qwen C10 | PENDING | `db_block.cpp` | dup of R2-HF-01 |

## Group D — P2P transport (core: libraries/net/) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R4-PT-01..05, GLM F17, Qwen I14 | PENDING | `message.hpp`, `core_messages.hpp`, `stcp_socket.cpp`, `node.cpp`, `pq_key.cpp` | GCN nonce bugs, node_id_t static_variant, transcript, rekey ordering, SHA-256→SHA-384 |

## Group E — PQ authority / consensus (core: libraries/chain/ + libraries/protocol/) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| Deepseek CORE-01..09 | PENDING | `transaction.cpp`, `account_evaluator.cpp`, `block.cpp`, `pq_authorization.hpp` | all-keys rule, classical early-return, digest byte flag, hybrid legs, witness sig |
| Arena R3-* | PENDING | `transaction.cpp`, `pq_authority_tests.cpp`, `account_evaluator.cpp`, `pq_authorization.hpp` | signing digest, tests, migrate_pq, crypto-agility floor, signature store budget |

## Group F — API surface (core: libraries/app/) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R3-API-05 | PENDING | `database_api.cpp:2786-2804` | O(N) migration stats scan |
| R3-API-08 | PENDING | `tests/tests/api_arity_tests.cpp` | BOOST_CHECK(true) stubs |

## Group G — Wallet V2 (core: libraries/wallet/) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| GLM F9, R4-PM-02/05/07, R4-W2-01/02 | PENDING | `wallet_sign.cpp`, `wallet.cpp`, `wallet_structs.hpp`, `confidential_evaluator.cpp` | encrypt_keys key derivation, FC_REFLECT, checksum assert, exit window |

## Group H — PQ memo (core libraries/protocol/ + JS + Python) — PENDING
| Item | Status | Files | Notes |
|------|--------|-------|-------|
| R4-PM-01, R4-PM-03 | PENDING | `pq_memo.cpp`, `pq_key.cpp` | hybrid classical leg, pq_kem_key_type |

## Independent workstreams (no C++ build; parallel with everything)
| Item | Status | Repo | Notes |
|------|--------|------|-------|
| Qwen I20 / Arena PO-03 | PENDING | workspace/formal | four-class classification cross-check |
| Arena PO-05 | PENDING | workspace/docs/security-target.md | 7 non-guarantees vs A3 §4.15 |
| Arena PO-04 | PENDING | workspace/docs/attack-tree.md | 6 missing attacks, USD prices |
| Arena PO-02 | PENDING | workspace/tooling | real mainnet block log + replay |
| Arena R7-PR-01..04 | PENDING | workspace | testnet evidence, witnesses, explorers, exchange, rollback |

## Dependency order
A → B → C → D → E → F → G → H (core groups serialized; independent groups parallel)

## Recommended agent allocation
| Agent | Repo | Owns | Build target |
|-------|------|------|--------------|
| Agent 1 (build) | core | A (done) → B → C | chain_test/witness_node/all_tests |
| Agent 2 (core) | core | D → E → F → G → H | same target — serialize builds with Agent 1 |
| Agent 3 | bitshares-js | serializer regen, PQ memo JS | npm test |
| Agent 4 | python-bitshares | objects.py, memo.py, variants.py | pytest |
| Agent 5 | workspace | formal/docs/tooling/R7-PR | none |

## Session state (2026-12-16)
- Group A: R0-BF-01 + R0-CM-03 complete; R0-CM-01 blocked on GitHub push credentials (FIXME-ses-20261216-100000)
- Group B: R2-LC-01 in progress — authority.hpp rewritten; need to verify compilation after fixing test references to removed fields
- Build target: `graphene_protocol` — currently blocked by fc pq_verifier.cpp #error (FC_PQ_REQUIRE_DUAL_VERIFIER without liboqs/AWSLC backend) — pre-existing, unrelated to Group B changes
