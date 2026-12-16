# TODO conflict classification — 65 open items (all in TODO.md; FIXME.md has 0 open)

## Conflict principle
Two agents must NOT edit the same file in parallel. Core C++ is a single slow build
(chain_test / witness_node / all_tests). JS and Python are independent builds. Formal/
tooling/docs have no build target.

## Group A — Build unblocker (workspace-level; sequential; one agent)
- R0-CM-01: fc submodule gitlink pins non-public commit (.gitmodules) — blocks clean clone
- R0-BF-01: liboqs hard-coded absolute path /workspace/tooling/liboqs_install (CMakeLists.txt)
- R0-CM-03: CI installs OpenSSL 3.0 but needs 3.5; no KAT step (.github/workflows)

## Group B — Legacy wire format / authority serialization (core: libraries/protocol/)
- R2-LC-01: authority codec (types.hpp/types.cpp)
- R2-LC-02: public_key_type operator< (types.hpp:181)
- R2-LC-04: authority encoding F.7 (types.hpp/types.cpp)
- R3-API-01: to_variant/from_variant public_key_type (types.cpp:78-85)
- R3-API-02: FC_REFLECT weight_threshold name (types.hpp)
Same files → sequential, one agent. Blocks JS/Python serializer sync.

## Group C — Hardfork safety / format selector (core: libraries/chain/)
- R2-HF-01: serialization_format_for_block (db_block.cpp:92-113)
- R2-HF-02: pq_activation_block_num committee-settable (chain_parameters.cpp do_apply)
- R2-HF-03: compute_state_hash per-block O(state) (db_block.cpp)
- Qwen C1: is_pq_serialization_active latch check (database.cpp)
- Qwen C2: dup of R2-HF-01
- Qwen C10: dup of R2-HF-03
db_block.cpp shared → sequential, one agent.

## Group D — P2P transport (core: libraries/net/)
- R4-PT-01..05 + GLM F17 (message.hpp, message.cpp, core_messages.hpp, stcp_socket.cpp, node.cpp)
- Qwen I14: pq_key_id SHA-256→SHA-384 (pq_key.cpp — different file, could pair with Group B agent)
Shared stcp_socket.cpp/node.cpp → sequential, one agent.

## Group E — PQ authority / consensus (core: libraries/chain/ + libraries/protocol/) — HIGHEST RISK
- Deepseek CORE-01..09: verify_authority, check_authority, account_migrate_pq, block/witness signing
- Arena R3-PV-01, R3-PV-09: PQ signing digest, pq_authority_tests.cpp
- Arena R3-KR-01, R3-KR-02, R3-KR-03: account_migrate_pq, recovery_commitment evaluators
- Arena R3-CA-01: pq_signature_store::add, committee evaluator
- Arena R3-PV-06: pq_signature_store construction (db_block.cpp:954-958)
Deeply intertwined consensus logic → sequential, one agent, full test re-run between items.

## Group F — API surface (core: libraries/app/)
- R3-API-05: get_pq_migration_stats (database_api.cpp:2786-2804, pq_authority_classification.cpp:81)
- R3-API-08: api_arity_tests.cpp, tooling/check_api_arity.py
Different file from Group E but same build target → serialize builds with E.

## Group G — Wallet V2 (core: libraries/wallet/)
- GLM F9, R4-PM-02, R4-PM-05, R4-W2-01, R4-W2-02 (wallet_sign.cpp, wallet.cpp, wallet_structs.hpp)
- R4-PM-07: confidential_evaluator.cpp (different file, same build)
Shared wallet files → sequential, one agent.

## Group H — PQ memo (core libraries/protocol/ + JS + Python)
- R4-PM-01: hybrid classical leg (core pq_memo.cpp + Python memo.py + JS PQMemo.js)
- R4-PM-03: pq_kem_key_type (core pq_key.cpp + Python variants.py + JS PublicKeyVariant.js)
Core side conflicts with Groups B/E (same libraries/protocol/). JS/Python sides are independent.

## Independent workstreams (no C++ build; parallel with everything)
- Qwen I20 / Arena PO-03: formal model four-class classification (model.py/PQAuthority.tla)
- Arena PO-05: docs/security-target.md rewrite (7 A3 §4.15 limits)
- Arena PO-04: docs/attack-tree.md prices (6 missing attacks, USD)
- Arena PO-02: real mainnet block log recording + replay (tooling)
- Arena R7-PR-01..04: testnet evidence, witness commitments, explorers, exchange conformance, rollback, releases

## Recommended agent allocation (4-5 agents)
| Agent | Repo | Owns | Build target |
|-------|------|------|--------------|
| Agent 1 | core | A + B + C | chain_test/witness_node/all_tests |
| Agent 2 | core | E + F + G + H-core | same target — serialize builds with Agent 1 |
| Agent 3 | bitshares-js | H-JS + serializer regen | npm test |
| Agent 4 | python-bitshares | H-Python + objects.py | pytest |
| Agent 5 | workspace | formal/docs/tooling/R7-PR | none |

## Dependency order
A → B → (JS/Python serializer sync) → E → F → G → H-core → cross-repo wire tests
Independent workstreams can start immediately.