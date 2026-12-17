# BTS-PQ-1 Multi-Session Coordination Plan

**Purpose**: Coordinate multiple OpenCode sessions working on disjoint conflict groups across the BTS-PQ-1 codebase. Each session owns a conflict group (disjoint file set) and develops independently. Dispatcher merges and runs single build/test cycle.

---

## Conflict Group Assignment (Source: `tooling/todo_conflict_classification.md`)

| Group | ID | Status | Owner Session | Files Owned | Build Target |
|-------|----|--------|---------------|-------------|--------------|
| **A** | Build Unblocker | ✅ DONE | (completed) | `.gitmodules`, `CMakeLists.txt`, `.github/workflows/build-and-test.ubuntu-release.yml` | `chain_test` |
| **B** | Authority Serialization | ✅ DONE | (completed) | `libraries/protocol/include/graphene/protocol/authority.hpp`, `types.hpp`, `types.cpp` | `chain_test` |
| **C** | Hardfork Safety / Format Selector | ✅ DONE | (completed) | `libraries/chain/db_block.cpp`, `chain_parameters.cpp`, `database.cpp` | `chain_test` |
| **D** | P2P Transport | ✅ DONE | (completed) | `libraries/net/stcp_socket.cpp`, `node.cpp`, `message.hpp`, `core_messages.hpp` | `chain_test` |
| **E** | PQ Authority / Consensus | 🟢 **ACTIVE** | SESSION 2 | `libraries/chain/database/evaluator.cpp`, `libraries/protocol/transaction.cpp`, `account_evaluator.cpp`, `block.cpp`, `pq_signature_store`, `pq_authority_classification` | `chain_test` |
| **F** | API Surface | ✅ DONE | (completed) | `libraries/app/database_api.cpp`, `tests/tests/api_arity_tests.cpp` | `chain_test` |
| **G** | Wallet V2 | 🟡 OPEN | **AVAILABLE** | `libraries/wallet/wallet_sign.cpp`, `wallet.cpp`, `wallet_structs.hpp` | `chain_test` |
| **H** | PQ Memo (core) | 🟢 **ACTIVE** | SESSION 3 | `libraries/protocol/pq_memo.cpp`, `pq_key.cpp` | `chain_test` |
| **I-JS** | JS SDK | 🟡 OPEN | **AVAILABLE** | `repos/bitshares-js/lib/` (all) | `npm test` |
| **I-PY** | Python SDK | 🟡 OPEN | **AVAILABLE** | `repos/python-bitshares/bitsharesbase/` (all) | `pytest` |
| **I-Formal** | Formal/Docs/Tooling | 🟡 OPEN | **AVAILABLE** | `formal/`, `docs/`, `tooling/` | none |

**Legend**: ✅ DONE = committed; 🟢 ACTIVE = currently being worked; 🟡 OPEN = available for new session

---

## How to Start a New Session for a Group

```bash
# 1. Create a worktree for isolation (prevents file conflicts)
cd /workspace/repos/bitshares-core
git worktree add ../agent-<GROUP> main
cd ../agent-<GROUP>

# 2. Start OpenCode in that directory
opencode

# 3. In OpenCode, claim your group in TODO.md:
#    Change `- [ ] R2-HF-01 ...` to `- [o] R2-HF-01 ...` for your items

# 4. Develop, test locally, commit
# 5. When done, push worktree changes for dispatcher merge
```

---

## Conflict Rules (Non-Negotiable)

1. **No two sessions edit the same file** - groups have disjoint file sets by design
2. **Core groups (A-H) share `chain_test` build** - only dispatcher runs builds
3. **Independent groups (I-JS, I-PY, I-Formal) build/test independently** - fully parallel
4. **All commits use standard author**: `opencode-agent[bot] <opencode-agent[bot]@users.noreply.github.com>` + `Co-authored-by: litepresence <litepresence@users.noreply.github.com>`

---

## Dispatcher Merge Protocol

Only the dispatcher (or designated merge session) runs builds and merges:

```bash
# 1. Collect completed worktrees
cd /workspace/repos/bitshares-core

# 2. Merge each completed group (squash or merge commits)
git merge ../agent-B   # authority serialization
git merge ../agent-C   # hardfork safety
git merge ../agent-D   # P2P transport
# ... etc.

# 3. Single build (always low priority)
nice -n 19 cmake --build _build --target chain_test -j3

# 4. Single test run
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test="<relevant_suites>"

# 5. If failures: fix in batch, rebuild once
# 6. Clean up worktrees after merge
git worktree remove ../agent-B
git worktree remove ../agent-C
# ...
```

---

## Group C Details (What I'm Working On)

### Items (from TODO.md lines 541-555):

| Item | File | Lines | Description |
|------|------|-------|-------------|
| R2-HF-01 | `db_block.cpp` | 92-113 | `serialization_format_for_block` moving boundary (`block_num > head_block_num()`) → record immutable activation height in `global_property` |
| R2-HF-02 | `chain_parameters.cpp` | `do_apply` | `pq_activation_block_num` committee-settable → reject proposals setting it; chain stamps in `do_apply` |
| R2-HF-03 | `db_block.cpp` | 1281-1318 | `compute_state_hash()` per-block O(state) → emit anchor once at activation+10min, empty elsewhere |
| Qwen C1 | `database.cpp` | 123-134 | `is_pq_serialization_active()` falls back to time floor → require latch OR emergency only |
| Qwen C10 | `db_block.cpp` | 1281-1318 | `compute_state_hash()` bound to signatures but AX-R10 deferred → gate off for Fork 1 or implement canonical AX-R10 |

### Files I Own (Exclusive):
- `libraries/chain/db_block.cpp`
- `libraries/protocol/chain_parameters.cpp`
- `libraries/chain/database.cpp`

### My Commits Will Be:
```bash
git add libraries/chain/db_block.cpp libraries/protocol/chain_parameters.cpp libraries/chain/database.cpp
git commit -m "fix(hardfork): immutable activation height; reject committee-set pq_activation_block_num; single anchor emission; latch-gated serialization

R2-HF-01: Record first current-format height in global_property; selector uses immutable height
R2-HF-02: Reject proposals setting pq_activation_block_num; chain stamps in do_apply
R2-HF-03: Emit state anchor once at activation+10min; remove per-block iteration
Qwen C1: is_pq_serialization_active() requires latch OR emergency, not time floor
Qwen C10: Gate state_anchor off for Fork 1 (deferred to Fork 2)

Co-authored-by: litepresence <litepresence@users.noreply.github.com>"
```

---

## Remaining Groups — Quick Start for Next Sessions

### Group D (P2P Transport) — Items: R4-PT-01..05, GLM F17, Qwen I14
**Files**: `stcp_socket.cpp`, `node.cpp`, `message.hpp`, `core_messages.hpp`, `pq_key.cpp`
**Key Fixes**:
- Remove version byte from `message_header`; negotiate v2 via hello `user_data`
- Restore `node_id_t = public_key_data` (33 bytes); ML-DSA identity in `user_data`
- Fix GCM: seal with counter nonce, directional HKDF keys, length prefix, nonce check
- Transcript = both hellos + both KEM CTs + ECDH secret; verify when `pq_version` advertised
- Symmetric rekey: ready marker under classical, confirm under GCM after both rekeyed

### Group E (Consensus) — Items: Deepseek CORE-01..09, Arena R3-*
**Files**: `transaction.cpp`, `account_evaluator.cpp`, `block.cpp`, `pq_authorization.hpp`, `pq_signature_store`
**Key Fixes**:
- Additive PQ weight (not all-keys); classical early-return regardless of PQ keys
- Explicit bool flag for PQ-in-scope (not digest byte)
- Verify both hybrid legs (classical compact sig + ML-DSA)
- `validate_pq_signee` in witness block validation; unified block-generation path
- Separate owner/active `address_keys` in `account_migrate_pq`; `pq_address_keys` field
- `sign_pq`/`sign_hybrid` with canonical digest + key_id binding

### Group F (API) — Items: R3-API-05, R3-API-08
**Files**: `database_api.cpp`, `api_arity_tests.cpp`
**Key Fixes**:
- Rate-limit `get_pq_migration_stats`; cache on maintenance sweep; value = account balances
- Replace `BOOST_CHECK(true)` with real arity verification; add `check_api_arity.py`

### Group G (Wallet V2) — Items: GLM F9 ✅, R4-PM-02 🟡, R4-PM-05 ✅, R4-PM-07 🟡, R4-W2-01 ✅, R4-W2-02 ✅
**Files**: `wallet_sign.cpp`, `wallet.cpp`, `wallet_structs.hpp`
**Key Fixes**:
- ✅ `encrypt_keys`: derive from user password + per-file salt + account-bound prefix
- ✅ Fix `unlock`/`set_password` key derivation mismatch; `kdf_identifier` for v1 import
- ✅ `local_memo_store` in `FC_REFLECT`; in-memory sent copies; zeroize on lock
- 🟡 R4-PM-02: `is_pq_serialization_active()` check in `sign_memo()` — requires chain state access
- 🟡 R4-PM-07: Confidential ops exit window — `confidential_evaluator.cpp` not in Group G file set

### Group H (PQ Memo Core) — Items: R4-PM-01 ✅, R4-PM-03 ✅
**Files**: `pq_memo.cpp`, `pq_key.cpp`
**Key Fixes**:
- ✅ R4-PM-01: Add ephemeral secp256k1 ECDH leg to hybrid memo; identical C++/JS/Python (C++ DONE)
- ✅ R4-PM-03: Add `pq_kem_key_type` (1568 bytes, BTSKEM) separate from `pq_public_key_type` — DONE

---

## Independent Groups (Can Start Immediately)

### Group I-JS (JS SDK)
**Repo**: `/workspace/repos/bitshares-js`
**Build**: `npm test` (seconds)
**Key Items**: PQ memo implementation (`lib/ecc/src/PQMemo.js`), KEM key variant, `pq_format` default legacy (already done)

### Group I-PY (Python SDK)
**Repo**: `/workspace/repos/python-bitshares`
**Build**: `pytest` (seconds)
**Key Items**: `variants.py` BTSKEM tag fix, `memo.py` already has hybrid ECDH

### Group I-Formal/Docs
**Repos**: `/workspace/formal/`, `/workspace/docs/`, `/workspace/tooling/`
**Key Items**: `security-target.md` (done), `attack-tree.md` (done), formal model cross-check, `R7-PR` testnet evidence

---

## Communication Protocol

| Channel | Purpose |
|---------|---------|
| `PLAN.md` | This file — single source of truth for assignments |
| `TODO.md` | Per-item tracking (`[o]` claimed, `[x]` done) |
| `FIXME.md` | Blockers requiring human/credentials |
| Git commits | Work product; dispatcher merges |
| Worktree branches | Isolation; `git worktree list` shows active |

---

## Current State (2026-12-17)

| Group | Session | Status |
|-------|---------|--------|
| A | — | ✅ DONE (commits: 99762cc, c3514d4, 9e85127, 07f0f51) |
| B | — | ✅ DONE (authority.hpp rewritten; tests pass) |
| **C** | — | ✅ DONE (commits: ca5a066, a81bd58, cca7a84, 416358e, 85cae67, c163aae, 74edf4c, bc7a1f9, c00dcd1, 5eac5ed) |
| **D** | Group D | ✅ DONE (commit b35ff82: R4-PT-01..05, Qwen I14, GLM F17) |
| E | — | 🟢 ACTIVE |
| **F** | Group F | ✅ DONE (commit 73b80ea: R3-API-05, R3-API-08) |
| G | Group G agent | 🟡 PARTIAL (4/6 items resolved: R4-W2-01, R4-W2-02, R4-PM-05, GLM F9; R4-PM-02/R4-PM-07 remain open — require chain state / different file set) |
| H | — | 🟡 OPEN |
| I-JS | — | 🟡 OPEN |
| I-PY | — | 🟡 OPEN |
| I-Formal | — | 🟡 OPEN |

---

## Next Steps

1. **This session** completes Group C → commits → marks `[x]` in TODO.md
2. **Dispatcher** merges Group C → build → test → if clean, marks Group C DONE
3. **New sessions** claim D, E, F, G, H, I-* by creating worktrees and editing TODO.md
4. **Dispatcher** batches merges → single build cycle per merge wave

---

## How to Use This Document

**If you are a new agent starting a session:**

1. Read this entire PLAN.md
2. Pick an OPEN group (D, E, F, G, H, I-JS, I-PY, I-Formal)
3. Create your worktree: `cd /workspace/repos/bitshares-core && git worktree add ../agent-<GROUP> main`
4. `cd ../agent-<GROUP>` and start OpenCode
4. In OpenCode, edit TODO.md: change your group's items from `- [ ]` to `- [o]`
5. Develop on your group's files only
6. Commit with standard author + Co-authored-by trailer
7. When done, signal dispatcher for merge

**If you are the dispatcher:**

1. Monitor worktrees with `git worktree list`
2. When a group signals ready, merge their worktree
3. Run single build: `nice -n 19 cmake --build _build --target chain_test -j3`
4. Run single test suite: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test="<suites>"`
5. If failures, fix in batch and rebuild once
6. Clean up worktree: `git worktree remove ../agent-<GROUP>`
7. Update PLAN.md status column

---

**Dispatcher Contact**: This session (Group C active). When Group C commits are ready, I'll signal for merge.

**Other Agents**: Read this file, pick an OPEN group, create worktree, claim in TODO.md, start coding.