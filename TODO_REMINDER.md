# TALISMAN — RETURN TO TODO.md

## Context
Working through BTS-PQ-1 core TODO items in `/workspace/TODO.md`, lowest difficulty first.
Paused mid-session while user was asleep. Resume at TODO.md line 512+.

## Completed This Session (14 items)

| Item | Description | Commit |
|------|-------------|--------|
| R3-PV-07 | PQ signing key validation in witness_create/update | 9822ae7 |
| GLM F14 | price_per_kbyte on PQ ops (78/79/80) | 9822ae7 |
| R2-HF-05 | compute_state_hash_for_block marked Fork 2 deferred | 85cae67 |
| R2-HF-09 | snapshot: commit to block_id + state_hash + verify | 3c8f9ce |
| GLM F2 | transfer uses pq_witness_deadline param | 77c1d7b |
| R2-HF-04 | state_anchor bound into PQ block signature | c163aae |
| R1-PV-11 | Remove unused chainbase_schema_version | 60a845f |
| R3-CA-03 | Unify PQ activation constant (1924992000) | a47c3f5 |
| WIRE-DL-01 | wire_corpus_tests deadline constants from HARDFORK_BTS_PQ_1_TIME | b3557c8 |
| SIGSTORE-T1 | pq_signature_store tag 1 rejection per A3 F.3 | b3557c8 |
| R2-CB-01 | Gate tags 78-80 behind hardfork | e796f18 |
| R3-CA-04 | Emergency sunset grace period | cca7a84 |
| GLM F12 | address_keys both-authorities refusal | 6b32fdb |
| R2-LC-05 | wire_compat_tests byte-vector comparison | 872764b |
| GLM F13 | strand-funds scan includes owner authority | b8e6a83 |
| GLM F15 | Standardize key identity on pq_key_id() | d0da938 |
| GLM F1 | Sunset guard skip-flag documentation | 416358e |
| Arena R3-PV-08 | Witness skips slot when PQ key but no local key | a3d75b5 |
| GLM F1 | Document sunset guard skip-flag safety | 416358e |

## All Core Test Suites Pass (13 suites)
pq_hardfork_gate_tests, wire_corpus_tests, pq_signature_store_tests, pq_migration_tests, activation_tests, governance_invariant_tests, operation_unit_tests, pq_memo_tests, p2p_node_tests, format_serving_tests, state_hash_tests, api_arity_tests, wire_compat_tests

## Remaining Items (79 total)
- 44 difficulty-8 (complex consensus/cross-branch changes)
- 27 difficulty-6 (moderate, mostly JS/Python/CI/docs/infrastructure)
- 10 difficulty-7

Key remaining difficulty-6 items:
- R0-CM-01: fc submodule pinned to non-existent ref (infrastructure, needs public push)
- GLM F9: Python/JS wallet read_memo_pq (not core)
- Arena R3-CA-02: disabled_pq_schemes enforcement
- Arena R3-CA-05: classify_authority misclassification
- Arena R3-API-03/06/07: API verify_authority changes
- Arena R3-PV-06: pq_signature_store caps
- GLM F5: PQ parameter bounds validation
- Mostly non-core or documentation items

## Build Commands
```
cd /workspace/repos/bitshares-core
nice -n 19 cmake --build _build --target chain_test -j3
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=<suite>
```

## Commit Convention
```
git -c user.name="opencode-agent[bot]" -c user.email="opencode-agent[bot]@users.noreply.github.com" \
  commit --author="opencode-agent[bot] <opencode-agent[bot]@users.noreply.github.com>" \
  -m "feat/fix(type): description\n\n<difficulty-X>\n\nCo-authored-by: litepresence <litepresence@users.noreply.github.com>"
```

## Working Directory
`/workspace/repos/bitshares-core` (clean working tree, all committed)