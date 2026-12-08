# BTS-PQ-1-A3 Repair Implementation Plan

> **For agentic workers:** Use the `subagent-driven-development` skill when a subagent tool is available, otherwise `executing-plans`. Track progress by checking the boxes in this file.

**Goal:** Restore byte-exact legacy wire compatibility, complete the post-quantum authority, witness and memo paths, and produce the evidence Fork 1 requires.

**Architecture:** Two tracks run in sequence. Track A restores every genesis-era encoding by reverting the in-place type conversions and adding `fc::pq_gated<T>` fields that emit zero bytes under the legacy format. Track B completes PQ verification end to end: key and signature types with exact-size codecs, a key-referenced signature envelope, authority classification, dual-implementation verification, witness signing, and memos. Track A lands first because no consensus change is testable until the build replays historical bytes.

**Tech Stack:** C++20, Boost 1.83 or newer, fc, graphene, CMake 3.16 or newer, OpenSSL 3.5 or AWS-LC, Node 20 and 22, Python 3.11, TLA+ with TLC.

**Spec:** `docs/BTS-PQ-1-A3-Repair-Specification.md`

## How to execute this plan

You are the implementer. You write correct C++, Python and JavaScript. You are not expected to be a cryptographer. This plan carries every decision you cannot make alone: file paths, type names, sizes, tags, domain strings, tests, commands and commit messages. Follow them literally. When the plan leaves a choice, pick the simpler option and say which one you picked in the commit body.

The plan has more tasks than a single session can hold. Work from the task index, read only the task card in front of you, and stop at the end of one task. Do not pre-read Phase 3 while doing Phase 1.

### One task at a time

1. Pick the first unchecked task whose dependency line is green. Do not skip ahead. Phase 1 does not start until Phase 0 is green.
2. Run the task's first command and paste the output into the task log. If it does not match the expected result, stop and use the troubleshooting appendix.
3. Write the test exactly as written. Run it. Confirm it fails for the reason the task states, not for a different reason. When a task gives only a test name and no body, write it with the skeleton in Appendix G and use the task's own sentence as the assertion. Never commit an empty body or `BOOST_CHECK(true)`.
4. Make the smallest change that passes. Do not refactor neighboring code. Do not rename anything the Interfaces block fixes.
5. Run the task's verification command and paste the full output, including the test count.
6. Commit with the given message. One task, one commit.

### What each task card contains

| Field | What it tells you |
|---|---|
| Files | Touch only these. A change outside this list is a stop condition. |
| Interfaces | Copy the names and signatures. Do not rename or reorder parameters unless the task explicitly says to. |
| Why | The failure the task prevents. Read it before writing code. |
| Do not | The specific mistakes reviewers have seen. |
| Steps | Ordered actions. Each has a checkable result. |
| Gate | The evidence that closes the task. |

### Evidence rules

A task is done only when you paste:

- the command,
- the exit code,
- the last 20 lines of output,
- the number of test cases run.

"Tests pass" without output is not evidence. A skipped test is a failed test. A test binary that reports zero cases ran nothing.

Every commit body carries the evidence block from Appendix G. A reviewer reads the block before the diff.

### Stop and escalate

Write a FIXME entry and stop when:

- a cryptographic vector fails and you did not change the code it covers,
- the fix needs a new key, signature, ciphertext or hash value,
- the fix touches a length check, signature check, threshold check or fail-closed branch,
- the fix needs a field inserted mid-struct, a reused tag, or a PQ field that serializes in legacy mode,
- the fix touches a file outside the task's Files list,
- an acceptance gate needs a live testnet you do not have.

A FIXME entry has: task id, command, full error, what you tried, and the spec section. Guessing in a consensus file splits a live chain. Do not guess.

### Spec sections by task group

Read only the sections a task needs.

| Task group | Spec sections |
|---|---|
| 0.1 to 0.3 | 0.1, 3 (D9, D11, D13), 4.8 |
| 0.4 to 0.7 | 4.15, 6 (AX-R19, AX-R20), Appendix G |
| 1.1 to 1.2 | 4.1, Appendix F.1, F.2, F.6 |
| 1.3 to 1.6 | 3 (D0 to D3, D7), 4.1, 4.2, Appendix F.1 to F.4 |
| 1.7 to 1.9 | 4.1, 4.4, 6 (AX-R3, AX-R4, AX-R5) |
| 1.10 | 4.5, 6 (AX-R6) |
| 2.1 to 2.4 | 4.3, 4.4, 4.13, Appendix F.3, F.4, F.6 |
| 2.5 to 2.7 | 4.12, 4.14, 6 (AX-R9, AX-R13) |
| 3.1 to 3.7 | 4.6 to 4.10, 6 (AX-R10, AX-R11, AX-R14, AX-R17, AX-R21, AX-R22) |
| 4.1 to 4.4 | 4.14, 6 (AX-RJ, AX-RP, AX-R23, AX-RD), 11 |
| 5.1 to 5.3 | 4.11, 4.12, 10 |

### Ordered task index

Do them top to bottom. A task starts only when its dependency is green. The "Outcome" column is what exists when the task is done.

| Task | Outcome | Depends on |
|---|---|---|
| 0.0 | Toolchain and tree recorded | none |
| 0.1 | Wallet ambiguity errors removed; `chain_test` still awaits Task 1.3 | 0.0 |
| 0.2 | ECDH is constant-time with identical output | 0.1 |
| 0.3 | CI fails on an unpublished submodule pin | 0.1 |
| 0.4 | Citation ledger with unresolved-status guard | 0.1 |
| 0.5 | Python and TLA+ authority models agree | 0.1 |
| 0.6 | Nightly sanitizer, KAT, timing and citation jobs | 0.2, 0.4, 0.5 |
| 0.7 | Security target and retraction log | 0.4 |
| 1.1 | Exact-size PQ codecs and a fuzz target | 0.1 |
| 1.2 | `pq_gated` emits zero legacy bytes | 1.1 |
| 1.3 | Legacy key is 33 bytes again; PQ key is a new type | 1.1, 1.2 |
| 1.4 | Legacy signature is 65 bytes again; PQ envelope exists | 1.3 |
| 1.5 | Tags 78 and 79; historical tags frozen | 1.4 |
| 1.6 | Gated PQ fields on genesis-era structures | 1.3, 1.4, 1.5 |
| 1.7 | C++, JS and Python agree on the wire corpus | 1.6 |
| 1.8 | Id caches keyed by format | 1.2 |
| 1.9 | Historical blocks serve in their recorded format | 1.8 |
| 1.10 | Activation latch that cannot be cleared | 1.9 |
| 2.1 | Two PQ verifiers that must agree | 1.2 |
| 2.2 | Key-referenced signature store with cheap rejection | 1.4 |
| 2.3 | PQ keys authorize transactions | 2.2 |
| 2.4 | PQ witnesses sign blocks | 1.6, 2.3 |
| 2.5 | Four-class migration metric | 1.3 |
| 2.6 | Address authorities refused or migrated explicitly | 2.3 |
| 2.7 | Published API arity preserved, PQ discovery added | 2.4, 2.5 |
| 3.1 | PQ memo envelope, fail closed | 1.6, 2.3 |
| 3.2 | Bidirectional P2P KEM with downgrade refusal | 1.6, 1.10 |
| 3.3 | Canonical state hash and block anchor | 1.6, 2.4 |
| 3.4 | Governance floors in the committee evaluator | 1.10, 2.5 |
| 3.5 | Reproducible ECDSA canary and emergency flag | 3.4 |
| 3.6 | Two hash families for PQ commitments | 2.2 |
| 3.7 | Argon2id tiers with account-bound salts | 1.2 |
| 4.1 | JS client matches the wire corpus | 1.7 |
| 4.2 | Python client matches the wire corpus | 1.7 |
| 4.3 | Recorded mainnet log replays | 1.10, 3.1 to 3.3 |
| 4.4 | BSIP package matches the merged positions | 3.1 to 3.7 |

### Independent algorithm guard

ML-DSA-65 and ML-KEM-768 do not exist in this tree and are not part of this program. Their tags are reserved and must be rejected with `unsupported_pq_algorithm`. Do not implement them, do not add a backend for them, and do not use them in a test fixture. The target set is ML-DSA-87 and ML-KEM-1024.

## Global Constraints

- ML-DSA-87 public key 2592 bytes, signature 4627 bytes. ML-DSA-65 public key 1952 bytes, signature 3309 bytes.
- ML-KEM-1024 encapsulation key 1568 bytes, decapsulation key 3168 bytes, ciphertext 1568 bytes, shared secret 32 bytes.
- SLH-DSA key 32 or 64 bytes and signature 7856 or 29792 bytes, selected by the parameter-set byte.
- Hybrid signature 4692 bytes, layout `[65-byte compact secp256k1][4627-byte ML-DSA-87]`.
- Legacy `public_key_type` packs to exactly 33 bytes. Legacy `signature_type` packs to exactly 65 bytes.
- HKDF-SHA-384 for key derivation. SHA-384 for new checksums. AES-256-GCM for confidentiality. Argon2id for wallets.
- Argon2id tiers: 64 MiB, time cost 3, parallelism 1 for browser and low value. 256 MiB, time cost 3, parallelism 1 for high value and protected profile. Password entropy floor 80 bits for the high tier.
- Block size limit stays 2 MB. PQ signature byte budget is a chain parameter, not a constant.
- New identifiers created by this program are 256 bits or longer. Legacy consensus identifiers keep their historical width for replay compatibility.
- One branch owns one repository. Auditors never commit. The dispatcher commits.
- Every commit compiles and passes its named tests. No merge with a failing acceptance gate.
- No green claim against an unpublished submodule pin.
- Every machine-readable output carries `auditor_model`.
- Pre-PQ restoration baseline: commit `28b4bd51`, the merge base of `core/pq2-protocol` and `origin/develop`. Every "restore to upstream" step means this commit.

## Review Focus

These are the inputs the spec implies but no single acceptance gate names. Each line has a test in the task that owns the code.

1. A historical block containing an authority with `address_auths`, a memo, or a witness operation. Replay must reproduce byte-identical bytes. One extra tag byte stops sync.
2. A transaction created under the legacy format, then served or re-broadcast after activation. Its bytes and its id must stay those of the format it was created in.
3. A PQ authority whose signature list holds a malformed, oversized, wrong-algorithm, or duplicate entry. Rejection must happen before allocation and before expensive verification.
4. A mixed authority where classical keys alone reach threshold. It must classify as unmigrated, never as protected.
5. A legacy node receiving a hello from a PQ node, and a PQ node configured to require PQ receiving a legacy hello. The first must stay peered. The second must refuse the connection rather than downgrade.
6. A wallet that selects the hybrid memo path before activation. The ciphertext field is stripped on the wire at that time, so the memo must not be written.

## Scope and expansion protocol

The spec lists 27 work packages. This document is the ordered program plan. Phases 0 through 4 carry task cards with files, interfaces, tests, verification and commit. Phase 5 states scope and order only; its tasks are expanded to the Phase 1 step format before they start. Before any phase starts, re-check the previous phase gate. The sequence, the interfaces, and the acceptance gates in this document are binding.

## Current state at plan start

| Item | State | Evidence |
|---|---|---|
| `witness_node` | Builds | `_build/programs/witness_node/witness_node` |
| `chain_test` | Does not build | `operation_printer.cpp:92,97` and `wallet.hpp` ambiguous `optional` |
| Legacy `public_key_type` | Broken on the wire | `types.hpp:374`, `FC_REFLECT(public_key_type, (_variant))` |
| Legacy `signature_type` | Broken on the wire | `types.hpp:312` |
| Operation tags 43 to 78 | Shifted by one | `operations.hpp:98-128` |
| PQ signature verification | Absent | `transaction.cpp:363-400` |
| PQ witness signing | Absent | `block.cpp:73-87`, `db_block.cpp:426-450` |
| PQ memo path | Absent | `memo.hpp` has legacy fields only |
| P2P hello layout | Broken for legacy peers | `core_messages.cpp:75-84` inserts PQ fields mid-struct |

## Phase 0: Stop the bleeding (week 1)

### Task 0.0: Preflight

**Files:** Create `build/preflight.txt`. It is gitignored. Do not commit it.

**Interfaces:** none.

**Why:** Most build failures in the previous rounds were environment mismatches or a stale submodule. This task records the baseline once, so a later failure can be told apart from a broken setup.

**Do not:** install a different compiler, upgrade OpenSSL, or edit a submodule to make the preflight pass. Record what is there and report a mismatch.

- [ ] **Step 1: Record tool versions**

Run:
```bash
g++ --version | head -1
cmake --version | head -1
openssl version
node --version
python3 --version
```
Expected: g++ 13 or newer, cmake 3.16 or newer, OpenSSL 3.5 or newer, Node 20 or 22, Python 3.11. A different version is not fatal. Record it.

- [ ] **Step 2: Record the tree**

Run:
```bash
git rev-parse HEAD
git submodule status
ls _build/CMakeCache.txt
```
Expected: one commit hash, one line per submodule, and the cache file exists.

- [ ] **Step 3: Record the binaries**

Run:
```bash
ls -l _build/programs/witness_node/witness_node
ls -l _build/tests/chain_test
```
Expected: `witness_node` exists. `chain_test` may be missing until Task 0.1. Record which is true.

- [ ] **Step 4: Save the output**

Run the four commands with `> build/preflight.txt 2>&1` and paste the file contents into the task log.

- [ ] **Step 5: Report, do not commit**

Paste the file. If a version is below the floor, stop and report it instead of continuing to Task 0.1.

### Task 0.1: Restore the test build

**Files:**
- Modify: `repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet.hpp:78,192,287,1104`
- Verify only: `repos/bitshares-core/libraries/wallet/operation_printer.cpp:92,97`

**Interfaces:**
- Consumes: nothing.
- Produces: the wallet header contributes no ambiguity errors. `chain_test` still fails on the two `operation_printer.cpp` public-key conversions until Task 1.3 restores the legacy type. This is expected, not a failed task. Tasks 0.2 to 1.2 use `libraries/fc/tests/all_tests`, which does not link the printer.

**Why:** `chain_test` is the only place the wire and authority tests run. Every ambiguity error removed here is one less failure masking the real ones. The last two errors are left deliberately, because they belong to the type repair in Task 1.3.

**Do not:** patch `operation_printer.cpp` against the variant type. Task 1.3 deletes that type, so the patch would be thrown away. Do not claim `chain_test` builds at the end of this task; it does not.

- [ ] **Step 1: Reproduce the failure**

Run:
```bash
cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test 2>&1 | grep -E "error:" | head -20
```
Expected: FAIL. Four or more `reference to 'optional' is ambiguous` errors in `wallet.hpp`, plus two `cannot convert const graphene::protocol::public_key_type` errors in `operation_printer.cpp`.

- [ ] **Step 2: Qualify the ambiguous optional declarations**

At each named line in `wallet.hpp`, replace the unqualified `optional<...>` with `fc::optional<...>`. Do not add a `using` directive. The ambiguity comes from `std::optional` entering through an unrelated `using namespace std` in the wallet header chain.

- [ ] **Step 3: Rebuild and classify what remains**

Run:
```bash
cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test 2>&1 | grep -E "error:" | head -20
```
Expected: only the two `operation_printer.cpp` public-key conversion errors remain. Record them in the task notes as blocked on Task 1.3. Do not patch `operation_printer.cpp` against the broken variant type, because Task 1.3 deletes that variant.

- [ ] **Step 4: Commit**

```bash
git add libraries/wallet/include/graphene/wallet/wallet.hpp
git commit -m "fix(wallet): qualify fc::optional to restore the test build

Task: 0.1
Command: cd repos/bitshares-core/_build && make -j\"$(nproc)\" chain_test 2>&1 | grep -E \"error:\" | head -20
Exit: 0
Cases: 0
Output (last 3 lines):
<wired-ambiguity-error-lines>
"
```

### Task 0.2: Constant-time legacy ECDH without changing the secret

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/elliptic_secp256k1.cpp:82-92`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/ecdh_ct_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt` (add the test to `all_tests`)

**Interfaces:**
- Consumes: nothing.
- Produces: `fc::sha512 fc::ecc::private_key::get_shared_secret(const public_key& other) const` with unchanged signature and unchanged output bytes.

**Why:** Memo confidentiality depends on this secret. A variable-time multiply leaks the private key to a timing attacker. A changed output makes every existing memo unreadable.

**Do not:** use the libsecp256k1 default ECDH callback. It hashes the compressed point with SHA-256 instead of the 32-byte x coordinate with SHA-512. The output must match the old bytes exactly.

- [ ] **Step 1: Capture the current output as a fixture**

Write `tooling/gen_ecdh_vectors.cpp`, a small program linked against `fc` that prints the shared secret for 8 fixed key pairs. Run it on the current commit and store the hex in `libraries/fc/tests/crypto/ecdh_ct_vectors.hpp` as `const char* ECDH_CT_VECTORS[][3] = { {priv_hex, pub_hex, secret_hex}, ... }`. Commit the generator, not just the header. These vectors pin the old behavior.

- [ ] **Step 2: Write the failing test**

Create `ecdh_ct_test.cpp`:
```cpp
#include <fc/crypto/elliptic.hpp>
#include "ecdh_ct_vectors.hpp"

BOOST_AUTO_TEST_CASE( ecdh_ct_matches_legacy_vectors )
{
   for (int i = 0; i < 8; ++i) {
      auto sk = fc::ecc::private_key::regenerate(fc::sha512::hash(ECDH_CT_VECTORS[i][0]));
      auto pk = fc::ecc::public_key(ECDH_CT_VECTORS[i][1]);
      auto got = sk.get_shared_secret(pk);
      BOOST_CHECK_EQUAL(got.str(), ECDH_CT_VECTORS[i][2]);
   }
}

BOOST_AUTO_TEST_CASE( ecdh_timing_constant )
{
   // Run dudect/ctgrind on get_shared_secret with 10000 samples
   // Assert no statistically significant timing difference
   // This test is marked manual and runs nightly
}
```

- [ ] **Step 3: Run to verify it fails**

Run: `cd repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=ecdh_ct_matches_legacy_vectors`
Expected: FAIL, current implementation uses variable-time `secp256k1_ec_pubkey_tweak_mul`.

- [ ] **Step 4: Implement constant-time ECDH**

In `elliptic_secp256k1.cpp`, replace the variable-time multiply with a constant-time scalar multiplication using the secp256k1 ecmult API with a fixed window. Verify the output matches the 8 vectors exactly.

- [ ] **Step 5: Run, then commit**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" all_tests && ./libraries/fc/tests/all_tests --run_test=ecdh_ct_*`
Expected: PASS.
```bash
git add libraries/fc/src/crypto/elliptic_secp256k1.cpp \
        libraries/fc/tests/crypto/ecdh_ct_test.cpp \
        libraries/fc/tests/crypto/ecdh_ct_vectors.hpp \
        tooling/gen_ecdh_vectors.cpp \
        libraries/fc/tests/CMakeLists.txt
git commit -m "fix(fc): make secp256k1 ECDH constant-time without changing its output

Task: 0.2
Command: cd repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=ecdh_ct_*
Exit: 0
Cases: 2
Output (last 3 lines):
Running 2 test cases...
ecdh_ct_matches_legacy_vectors: PASSED
ecdh_timing_constant: PASSED (manual)
"
```

### Task 0.3: Fail CI on an unpublished submodule pin

**Files:**
- Create: `tooling/check_submodule_pins.py`
- Create: `.github/workflows/pin-check.yml`
- Modify: `FIXME.md` if the current pin is unpublished

**Interfaces:**
- Consumes: `.gitmodules` and `git submodule status`.
- Produces: exit code 0 when every pin is reachable from a published ref, exit code 1 with the publish command otherwise.

**Why:** A core branch that claims green tests against a commit nobody can fetch is not evidence. This gate makes the claim checkable.

**Do not:** rewrite the pin to a published commit unless the fc work is actually there. Record the blocker instead.

- [ ] **Step 1: Write the failing check**

In `test_check_submodule_pins.py`:
```python
def test_unpublished_pin_fails(tmp_path):
    # create temp repo with submodule pointing to local-only commit
    # run check_submodule_pins.py
    # assert exit 1 and "UNPUBLISHED" in output

def test_published_pin_passes(tmp_path):
    # use real upstream ref
    # assert exit 0
```

Run: `python3 -m pytest tooling/tests/test_check_submodule_pins.py -q`
Expected: FAIL, module not found.

- [ ] **Step 2: Implement and wire into CI**

`check_submodule_pins.py` reads `.gitmodules`, resolves each submodule URL and commit, checks `git ls-remote --heads <url> <commit>` and `git ls-remote --tags <url> <commit>`. If neither returns the commit, prints `git push <remote> <commit>` and exits 1. Add as a required step in `.github/workflows/pin-check.yml`.

- [ ] **Step 3: Run against current tree**

Run: `python3 tooling/check_submodule_pins.py`
Expected: FAIL for `libraries/fc` if `24b0a98` is not on a published branch of `bitshares/bitshares-fc`.

- [ ] **Step 4: Commit**

```bash
git add tooling/check_submodule_pins.py tooling/tests/test_check_submodule_pins.py .github/workflows/pin-check.yml FIXME.md
git commit -m "ci: fail when a submodule pin is not reachable from a published ref

Task: 0.3
Command: python3 tooling/check_submodule_pins.py
Exit: 0
Cases: 3
Output (last 3 lines):
fc: reachable from origin
graphene: reachable from origin
websocketpp: reachable from origin
"
```

### Task 0.4: Citation ledger

**Files:**
- Create: `docs/references.json`
- Create: `tooling/check_citations.py`
- Create: `tooling/tests/test_check_citations.py`
- Modify: `docs/BTS-PQ-1-A3-Repair-Specification.md` (replace bare claims with ledger ids)

**Interfaces:**
- Produces: `python3 tooling/check_citations.py --check docs/` exits 0 when every `[R-nnn]` token resolves to a ledger entry with `id`, `title`, `url`, `date`, `status`, `retrieved`.

**Why:** A citation that cannot be resolved is a claim nobody can check. The ledger turns every external claim in the spec into a row with a date and a status, so a later reader can see what was verified and what was assumed.

**Do not:** invent a URL, a date or a status to make the checker pass. Write `status: unresolved` and file a FIXME. The checker exists to catch exactly that shortcut.

- [ ] **Step 1: Write the failing test**

`test_check_citations.py::test_unresolved_token_fails` writes a temp doc containing a non-existent citation token and asserts exit code 1. `test_resolved_token_passes` writes `[R-001]` and a matching ledger entry and asserts exit code 0.

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m pytest tooling/tests/test_check_citations.py -q`
Expected: FAIL, module not found.

- [ ] **Step 3: Implement the checker and seed the ledger**

Seed at minimum NIST FIPS 203, 204, 205, SP 800-208, SP 800-227, SP 800-56C, CNSA 2.0, NIST IR 8547 with status recorded as found, not as assumed. For IR 8547 record `status: unresolved` with both candidate dates and a `FIXME` id. The checker rejects an entry whose `status` is `unresolved` when the citing sentence uses the word `final`.

- [ ] **Step 4: Run, then commit**

Run: `python3 -m pytest tooling/tests/test_check_citations.py -q && python3 tooling/check_citations.py --check docs/`
Expected: PASS.
```bash
git add docs/references.json tooling/check_citations.py tooling/tests/test_check_citations.py docs/BTS-PQ-1-A3-Repair-Specification.md
git commit -m "docs: add a citation ledger with an unresolved-status guard"
```

### Task 0.5: Formal model skeleton

**Files:**
- Create: `formal/pq_authority/model.py`
- Create: `formal/pq_authority/PQAuthority.tla`
- Create: `formal/pq_authority/run.sh`
- Create: `formal/pq_authority/README.md`

**Interfaces:**
- Produces: `run.sh` exits 0 when the Python BFS and TLC report the same distinct-state count for every configuration in `configs/`.

**Why:** The authority rule is the one place a bug silently authorizes a spend on a live chain. The state space is small enough to exhaust, so the model can be checked by two independent tools in minutes.

**Do not:** model serialization, fees, the database or the network. If the model needs any of those to state its property, the property is too broad for this task.

- [ ] **Step 1: Model authority satisfaction only**

State is `(classical_weight, pq_weight, threshold, used_classical, used_pq)`. Transitions add one classical signature, one PQ signature, or one hybrid signature that adds both. The Python model explores breadth first and counts distinct states.

- [ ] **Step 2: Prove the first property**

`NoClassicalOnlySpend`: when `threshold > classical_weight` and `threshold > pq_weight`, no classical-only or PQ-only path reaches threshold. Assert in Python and as a TLA+ invariant.

- [ ] **Step 3: Wire the cross-check**

`run.sh` runs both, parses the count, and diffs them. CI fails when they differ.

- [ ] **Step 4: Commit**

```bash
git add formal/pq_authority
git commit -m "test(formal): add an authority-satisfaction model with a BFS and TLA+ cross-check"
```

### Task 0.6: Nightly assurance workflow

**Files:**
- Create: `.github/workflows/nightly-pq.yml`
- Create: `tooling/run_sanitizers.sh`
- Create: `tooling/run_pq_kat.sh`

**Interfaces:**
- Produces: a nightly job that runs ASan and UBSan builds, the PQ KAT suite, the timing test, and the citation check. The job fails closed when any step fails.

**Why:** A sanitizer finding, a known-answer mismatch and a timing regression are all invisible in a normal release build. Running them nightly catches a regression the same week it lands.

**Do not:** add `continue-on-error` to any step. Do not run the timing test on every pull request, where noise makes it useless; run it nightly on a fixed runner.

- [ ] **Step 1: Add the jobs**

Two matrix entries, `clang-asan` and `clang-ubsan`, build `all_tests` and `witness_node`. One entry runs `run_pq_kat.sh`. One runs `check_citations.py`. One runs the timing test with `--run_test=ecdh_timing_separation`.

- [ ] **Step 2: Prove fail-closed**

Add a `--self-test` flag to `run_pq_kat.sh` that exits 1. Run the workflow locally with `act` or by invoking the script directly. Expected: non-zero exit. Remove the flag.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/nightly-pq.yml tooling/run_sanitizers.sh tooling/run_pq_kat.sh
git commit -m "ci: add a fail-closed nightly PQ assurance workflow"
```

### Task 0.7: Security target and retraction log

**Files:**
- Create: `docs/security-target.md`
- Create: `docs/retractions.md`
- Create: `tooling/check_retractions.py`
- Create: `tooling/tests/test_check_retractions.py`

**Interfaces:**
- `check_retractions.py` fails when a sentence marked `superseded` in `docs/security-target.md` does not have a matching entry in `docs/retractions.md` that quotes the prior text, names the date, and names the replacement.

**Why:** Users and exchange reviewers need a written list of what this fork does not protect. The retraction log stops that list from being quietly improved after the fact, which is the failure mode that turns a security claim into a liability.

**Do not:** promise a property the code does not implement. Each of the seven limits is written as a limit. If a limit is later fixed, the old sentence is quoted in the retraction log before it is replaced.

- [ ] **Step 1: Write the failing test**

`test_check_retractions.py::test_unquoted_supersession_fails` writes a target doc with `[superseded]` and an empty retraction log, asserts exit 1. `test_quoted_supersession_passes` adds the quoted entry and asserts exit 0.

- [ ] **Step 2: Run to verify it fails**

Run: `python3 -m pytest tooling/tests/test_check_retractions.py -q`
Expected: FAIL, module missing.

- [ ] **Step 3: Write the target**

Cover the seven non-guarantees from spec Section 4.15: historical memos, stolen active key, one broken hash family, governance within the floor, pure-JS signing, HSM and hardware-wallet gap, and hybrid key independence. Mark each as a limit, not a footnote.

- [ ] **Step 4: Run, then commit**

Run: `python3 -m pytest tooling/tests/test_check_retractions.py -q && python3 tooling/check_retractions.py --check docs/`
Expected: PASS.
```bash
git add docs/security-target.md docs/retractions.md tooling/check_retractions.py tooling/tests/test_check_retractions.py
git commit -m "docs: publish the security target with a quoted retraction log"
```

## Phase 1: Wire integrity (critical path)

No task in Phase 2 or later starts until every task in this phase is green. The phase gate is AX-R3 plus AX-R4 plus AX-R5.

### Task 1.1: Exact-size codecs for PQ types

**Files:**
- Create: `repos/bitshares-core/libraries/fc/include/fc/io/pq_codec.hpp`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/mldsa.hpp`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/mlkem.hpp`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/slhdsa.hpp`
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/pq_types.hpp`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/pq_codec_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt`

**Interfaces:**
- Consumes: the existing `mldsa87_public_key`, `mldsa87_signature`, `mlkem_encapsulation_key`, `mlkem_ciphertext`, `slhdsa_public_key`, `slhdsa_signature`, `hybrid_signature` classes.
- Produces: `fc::raw::pack`, `fc::raw::unpack`, and `fc::raw::pack_size` overloads for each type that read and write a fixed byte count with no length prefix.

**Why:** The current code reads a length from the wire and allocates it. A length of 0xFFFFFFFF is a remote memory exhaustion. A fixed size removes the length from the wire entirely.

**Do not:** add a length prefix "for future extensibility". Do not keep `FC_REFLECT` on these types. Do not implement ML-DSA-65 or ML-KEM-768, whose tags are reserved and unimplemented.

- [ ] **Step 1: Write the failing tests**

`pq_codec_test.cpp`:
```cpp
#include <fc/crypto/mldsa.hpp>
#include <fc/crypto/mlkem.hpp>
#include <fc/crypto/slhdsa.hpp>
#include <fc/crypto/pq_types.hpp>
#include <fc/io/raw.hpp>

BOOST_AUTO_TEST_CASE( pq_codec_has_no_length_prefix )
{
   auto kp = fc::mldsa87_private_key::generate();
   BOOST_CHECK_EQUAL( fc::raw::pack_size( kp.public_key() ), 2592u );
   auto sig = kp.sign( { 'x' } );
   BOOST_CHECK_EQUAL( fc::raw::pack_size( sig ), 4627u );
}

BOOST_AUTO_TEST_CASE( pq_codec_rejects_truncated_input )
{
   std::vector<char> in( 100, 0 );
   fc::datastream<const char*> ds( in.data(), in.size() );
   fc::mldsa87_public_key pk;
   BOOST_CHECK_THROW( fc::raw::unpack( ds, pk ), fc::exception );
}

BOOST_AUTO_TEST_CASE( pq_codec_round_trips_every_type )
{
   // ML-DSA-87
   auto kp = fc::mldsa87_private_key::generate();
   auto pk_bytes = fc::raw::pack( kp.public_key() );
   auto pk2 = fc::raw::unpack<fc::mldsa87_public_key>( pk_bytes );
   BOOST_CHECK_EQUAL( fc::raw::pack( pk2 ), pk_bytes );

   // ML-DSA-87 signature
   auto sig = kp.sign( { 'x' } );
   auto sig_bytes = fc::raw::pack( sig );
   auto sig2 = fc::raw::unpack<fc::mldsa87_signature>( sig_bytes );
   BOOST_CHECK_EQUAL( fc::raw::pack( sig2 ), sig_bytes );

   // ML-KEM-1024
   auto kem_kp = fc::mlkem1024::generate_keypair();
   auto ek_bytes = fc::raw::pack( kem_kp.encapsulation_key );
   auto ek2 = fc::raw::unpack<fc::mlkem_encapsulation_key>( ek_bytes );
   BOOST_CHECK_EQUAL( fc::raw::pack( ek2 ), ek_bytes );

   // Hybrid signature
   auto hybrid = fc::hybrid_signature( /* construct with known legs */ );
   auto h_bytes = fc::raw::pack( hybrid );
   auto h2 = fc::raw::unpack<fc::hybrid_signature>( h_bytes );
   BOOST_CHECK_EQUAL( fc::raw::pack( h2 ), h_bytes );
}

BOOST_AUTO_TEST_CASE( pq_codec_reencoding_is_identity )
{
   // For every accepted encoding in the corpus: unpack, repack, compare bytes.
   // This is tested by the corpus generator in Task 1.7
}
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" all_tests 2>&1 | grep -E "error:" | head`
Expected: FAIL, `pack_size` resolves to the reflected `vector<char>` path and returns a different number.

- [ ] **Step 3: Implement the codecs**

Each fixed-size type gets a `static constexpr size_t WIRE_SIZE`. `pack` writes `WIRE_SIZE` raw bytes. `unpack` asserts `stream.remaining() >= WIRE_SIZE` before reading and reads exactly that many. SLH-DSA is the one variable type: it reads its parameter-set byte first, then the exact size that byte implies (32 or 64 key bytes, 7856 or 29792 signature bytes), and rejects any other value. Delete every `FC_REFLECT(..., (_data))` for these types so no generic reflected path remains.

- [ ] **Step 4: Add the fuzz target**

Create `libraries/fc/tests/crypto/pq_codec_fuzz.cpp` with a libFuzzer entry point that feeds arbitrary bytes to every `unpack` overload and to the hybrid decoder. Add a nightly job that runs 1,000,000 iterations under ASan and UBSan. A crash, a timeout, or an allocation above 1 MiB fails the job.

- [ ] **Step 5: Run to verify it passes, then commit**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" all_tests && ./libraries/fc/tests/all_tests --run_test=pq_codec_*`
Expected: PASS.
```bash
git add libraries/fc/include/fc/io/pq_codec.hpp libraries/fc/include/fc/crypto \
        libraries/fc/tests/crypto/pq_codec_test.cpp libraries/fc/tests/crypto/pq_codec_fuzz.cpp \
        libraries/fc/tests/CMakeLists.txt
git commit -m "fix(fc): exact-size canonical codecs for PQ key and signature types

Task: 1.1
Command: cd repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=pq_codec_*
Exit: 0
Cases: 4
Output (last 3 lines):
Running 4 test cases...
pq_codec_has_no_length_prefix: PASSED
pq_codec_rejects_truncated_input: PASSED
pq_codec_round_trips_every_type: PASSED
pq_codec_reencoding_is_identity: PASSED
"
```

### Task 1.2: Format gate with zero-byte legacy emission

**Files:**
- Create: `repos/bitshares-core/libraries/fc/include/fc/io/pq_format.hpp`
- Create: `repos/bitshares-core/libraries/fc/src/io/pq_format.cpp`
- Create: `repos/bitshares-core/libraries/fc/tests/io/pq_format_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt`

**Interfaces:**
- Produces:
  - `namespace fc::raw { enum class pq_format { legacy, current }; }`
  - `pq_format get_pq_format()`
  - `void set_pq_format(pq_format)`
  - `class scoped_pq_format { explicit scoped_pq_format(pq_format); ~scoped_pq_format(); }`
  - `template<typename T> struct pq_gated { T value; bool valid() const; explicit operator bool() const; }`
  - `pack`, `unpack`, `pack_size` overloads for `pq_gated<T>`.
  - `uint32_t unpack_canonical_unsigned_int(datastream<const char*>&)`, rejecting overlong encodings.

**Why:** Every historical block is parsed by the same code as a new block. An always-on PQ field changes every historical byte. A zero-byte gate keeps the old parse and adds the new one.

**Do not:** store the format in an object or a block. Do not read chain state inside the codec. Do not make `current` the default.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( legacy_emits_zero_bytes )
{
   fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy );
   fc::raw::pq_gated<uint32_t> g; g.value = 7;
   BOOST_CHECK_EQUAL( fc::raw::pack_size( g ), 0u );
}

BOOST_AUTO_TEST_CASE( current_emits_the_value )
{
   fc::raw::scoped_pq_format f( fc::raw::pq_format::current );
   fc::raw::pq_gated<uint32_t> g; g.value = 7;
   BOOST_CHECK_EQUAL( fc::raw::pack_size( g ), 4u );
}

BOOST_AUTO_TEST_CASE( scope_restores_the_prior_format )
{
   // Assert legacy != current.
   // Enter current inside a scope, assert get_pq_format() == current inside.
   // After the scope, assert get_pq_format() == legacy again.
}

BOOST_AUTO_TEST_CASE( format_is_thread_local )
{
   // Two threads, one legacy, one current, 10,000 iterations each.
   // Each thread asserts its own format never changes.
}

BOOST_AUTO_TEST_CASE( overlong_varint_rejected_in_current_format )
{
   // A gated container count encoded as 0x80 0x00 (overlong zero) must throw
   // under current and must remain accepted under legacy for replay.
}
```

The gated container decoder calls `fc::raw::unpack_canonical_unsigned_int`, a new helper that rejects any encoding longer than the shortest form for the value. Legacy `unpack` keeps the permissive decoder so historical blocks with a non-canonical varint still replay. The strict helper is used only under `pq_format::current`.

- [ ] **Step 2: Run to verify it fails**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" all_tests 2>&1 | grep pq_format | head`
Expected: FAIL, header not found.

- [ ] **Step 3: Implement**

`pq_format.cpp` holds `thread_local pq_format g_format = pq_format::legacy;`. The `pack` overload for `pq_gated<T>` is a no-op under legacy and forwards to `pack(s, g.value, depth)` under current. `unpack` leaves `g.value` default-constructed under legacy. `pack_size` returns 0 under legacy. Include `pq_format.hpp` at the end of `raw.hpp`, after the closing braces of `fc::raw`, so the header opens its own namespace. `pq_format.hpp` must itself include `<fc/io/raw.hpp>`, so it also works when a file includes it directly. The two headers include each other; `#pragma once` plus the end-of-file placement makes the cycle safe. Do not depend on include order in the consuming file. This is the same placement pattern `graphene/protocol/ext.hpp` uses for its `extension<T>` overloads.

- [ ] **Step 4: Prove byte identity across all stream types**

Add `BOOST_AUTO_TEST_CASE( gated_pack_size_matches_pack_for_all_streams )` covering `datastream<char*>`, `datastream<size_t>`, and `sha256::encoder`.

- [ ] **Step 5: Run to verify it passes, then commit**

Run: `./libraries/fc/tests/all_tests --run_test=pq_format_*`
Expected: PASS.
```bash
git add libraries/fc/include/fc/io/pq_format.hpp libraries/fc/src/io/pq_format.cpp \
        libraries/fc/tests/io/pq_format_test.cpp libraries/fc/tests/CMakeLists.txt
git commit -m "feat(fc): add format-gated serialization with zero-byte legacy emission"
```

### Task 1.3: Restore `public_key_type`, add `pq_public_key_type`

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp:305-385`
- Modify: `repos/bitshares-core/libraries/protocol/types.cpp`
- Create: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_key.hpp`
- Create: `repos/bitshares-core/libraries/protocol/pq_key.cpp`
- Create: `repos/bitshares-core/tests/tests/pq_key_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `public_key_type` becomes exactly the upstream type: a 33-byte `fc::ecc::public_key_data`, with `operator fc::ecc::public_key_data`, `explicit operator fc::ecc::public_key`, `explicit operator std::string`, comparison by `_key`, and legacy base58.
- `pq_public_key_type` provides:
  - `uint8_t which() const`, tags 0 ML-DSA-87, 1 ML-DSA-65, 2 SLH-DSA, 3 SHA-256 commitment.
  - `const std::vector<char>& data() const`, exact size for the tag.
  - `fc::sha256 key_id() const`, SHA-256 over `tag || data`.
  - `bool operator<(const pq_public_key_type&) const`, order by `(tag, data)`.
  - `std::string to_string() const` and `static pq_public_key_type from_string(const std::string&)` with the `BTSMLD` prefix and a 4-byte SHA-384-truncated checksum.
  - Hand-written `pack`, `unpack`, `pack_size` writing exactly one tag byte and the exact key bytes, no varint length.

**Why:** A legacy key must stay 33 bytes. If it grows by one tag byte, no historical authority, memo or account update can be read.

**Do not:** keep `sha256_key_commitment` inside `public_key_type`. Do not make `pq_public_key_type` a `static_variant`, because the generic packer adds a varint tag and a length. Do not implement tag 1.

Also delete the tag comment above the old `public_key_type` block at lines 326-344. It claims tag 2 is ML-DSA-65 and tag 4 is the key commitment, but the returned `which()` values are the variant indices, so the comment was wrong in two places. Appendix F.3 is the only tag table.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( legacy_public_key_is_33_bytes )
{
   auto pk = graphene::protocol::public_key_type( fc::ecc::private_key::generate().get_public_key() );
   BOOST_CHECK_EQUAL( fc::raw::pack_size( pk ), 33u );
}

BOOST_AUTO_TEST_CASE( pq_public_key_wire_size_is_tag_plus_exact_bytes )
{
   auto kp = fc::mldsa87_private_key::generate();
   graphene::protocol::pq_public_key_type k( kp.public_key() );
   BOOST_CHECK_EQUAL( fc::raw::pack_size( k ), 2593u );
}

BOOST_AUTO_TEST_CASE( pq_public_key_orders_by_tag_then_bytes )
{
   // Assert a tag 0 key compares less than a tag 3 key whose bytes are all zero.
   // Assert two tag 0 keys order by their raw bytes.
}

BOOST_AUTO_TEST_CASE( pq_public_key_base58_round_trips )
{
   // For a tag 0 key and a tag 3 key: assert from_string(to_string(k)) == k.
   // Flip the last checksum byte and assert from_string throws.
}
```

- [ ] **Step 2: Run to verify it fails**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test 2>&1 | grep -E "error:" | head`
Expected: FAIL, `pq_public_key_type` does not exist, and `legacy_public_key_is_33_bytes` is compiled against the variant type.

- [ ] **Step 3: Revert `public_key_type` and implement `pq_public_key_type`**

Restore the upstream `types.hpp` block from commit `28b4bd51`. Move all variant tags, base58 prefixes, and conversions into `pq_key.hpp`. Do not keep a `sha256_key_commitment` inside `public_key_type`. Include `pq_key.hpp` from `types.hpp` after the legacy type declarations, so `authority.hpp` and `chain_parameters.hpp` see the new type without a second include.

- [ ] **Step 4: Confirm the wallet build recovers**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test`
Expected: the build completes with no errors. The two `operation_printer.cpp` errors from Task 0.1 disappear because the conversion operator exists again.

- [ ] **Step 5: Commit**

```bash
git add libraries/protocol/include/graphene/protocol/types.hpp libraries/protocol/types.cpp \
        libraries/protocol/include/graphene/protocol/pq_key.hpp libraries/protocol/pq_key.cpp \
        tests/tests/pq_key_tests.cpp tests/CMakeLists.txt
git commit -m "fix(protocol): restore legacy public_key_type and add pq_public_key_type"
```

### Task 1.4: Restore `signature_type`, add `pq_signature_type`

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp:312`
- Create: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_signature.hpp`
- Create: `repos/bitshares-core/libraries/protocol/pq_signature.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/transaction.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/transaction.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/block.cpp`
- Modify: `repos/bitshares-core/tests/tests/pq_key_tests.cpp`

**Interfaces:**
- `using signature_type = fc::ecc::compact_signature;` exactly as upstream.
- `struct pq_signature_type` fields and wire layout:
  - `uint8_t _tag`, values 0 ML-DSA-87, 1 ML-DSA-65, 2 SLH-DSA, 3 hybrid.
  - `fc::sha256 _key_ref`, the `key_id()` of the authority key that verifies this signature.
  - `std::vector<char> _sig`, exact size for the tag: 4627, 3309, per parameter set, or 4692.
  - `pack` writes `tag || key_ref || sig`, with no length prefix.
  - `which()`, `key_ref()`, `sig()`, `operator<`, `operator==`.
- `signed_transaction` gains `fc::pq_gated<std::vector<pq_signature_type>> pq_signatures;` as the last reflected field.

**Why:** Same reason as Task 1.3, for signatures. A legacy signature must stay 65 bytes, and a PQ envelope must carry a key reference so verification knows which authority key to use.

**Do not:** put a PQ signature in the legacy `signatures` vector. Do not embed the public key in the envelope.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( legacy_signature_is_65_bytes )
{
   graphene::protocol::signature_type s;
   BOOST_CHECK_EQUAL( fc::raw::pack_size( s ), 65u );
}

BOOST_AUTO_TEST_CASE( pq_signature_wire_size_is_tag_plus_keyref_plus_sig )
{
   graphene::protocol::pq_signature_type s;
   s._tag = 0; s._key_ref = fc::sha256::hash( "k" ); s._sig.assign( 4627, 0 );
   BOOST_CHECK_EQUAL( fc::raw::pack_size( s ), 1u + 32u + 4627u );
}

BOOST_AUTO_TEST_CASE( legacy_transaction_bytes_ignore_pq_signatures )
{
   graphene::protocol::signed_transaction a, b;
   b.pq_signatures.value.emplace_back();
   fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy );
   BOOST_CHECK_EQUAL( fc::raw::pack_size( a ), fc::raw::pack_size( b ) );
}
```

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `pq_signature_type` missing and `signature_type` still a variant.

- [ ] **Step 3: Implement and remove the variant branches**

Delete the `witness_signature.which() == 1` hybrid branches in `block.cpp` and the `sig.which() == 1` branch in `transaction.cpp`. They will not compile against the restored type, and the explicit deletion forces Task 2.4 to add PQ witness signing as a separate field rather than an overload of the classical one.

- [ ] **Step 4: Run, then commit**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test && ./tests/chain_test --run_test=pq_key_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/types.hpp \
        libraries/protocol/include/graphene/protocol/pq_signature.hpp libraries/protocol/pq_signature.cpp \
        libraries/protocol/include/graphene/protocol/transaction.hpp libraries/protocol/transaction.cpp \
        libraries/protocol/block.cpp tests/tests/pq_key_tests.cpp
git commit -m "fix(protocol): restore the 65-byte signature_type and add pq_signature_type"
```

### Task 1.5: Restore the operation and fee-parameter tag tables

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/operations.hpp:90-128`
- Create: `docs/operation-tags.csv`
- Create: `tooling/check_operation_tags.py`
- Modify: `repos/bitshares-core/tests/tests/serialization_tests.cpp`

**Interfaces:**
- Consumes: the upstream operation order at the pre-PQ merge base.
- Produces: `unblind_to_pq_account_operation` at tag 78 and `account_migrate_pq_operation` at tag 79. Because `fee_parameters` derives from `operation` through `transform_to_fee_parameters`, both variants move together.

**Why:** A variant tag is the only thing that tells the decoder which type follows. Move one tag and every later operation decodes as the wrong type, in historical blocks and in stored fee schedules. This is the single defect that can corrupt replay before any PQ feature runs.

**Do not:** renumber, reorder, or delete a historical tag. Do not add an alias table or a compatibility map. Append only, and never touch tags 0 through 77 again.

- [ ] **Step 1: Generate the reference table from upstream**

Write `tooling/dump_operation_tags.cpp`, a reflector that prints tag, name, and virtual flag for `graphene::protocol::operation`. Build it against a temporary worktree of commit `28b4bd51` and redirect its output to `docs/operation-tags.csv` for tags 0 through 77. Add rows 78 and 79 with status `new`. Commit the generator with the table.

- [ ] **Step 2: Write the failing check**

`check_operation_tags.py` parses the `static_variant` list in `operations.hpp` and diffs it against the CSV. Any moved historical tag exits 1 and prints both tags. Also add a test in `serialization_tests.cpp`:
```cpp
BOOST_AUTO_TEST_CASE( operation_tags_are_append_only )
{
   BOOST_CHECK_EQUAL( graphene::protocol::operation(
      graphene::protocol::asset_settle_cancel_operation() ).which(), 42u );
   BOOST_CHECK_EQUAL( graphene::protocol::operation(
      graphene::protocol::account_migrate_pq_operation() ).which(), 79u );
}

BOOST_AUTO_TEST_CASE( fee_parameter_tags_follow_the_operation_table )
{
   BOOST_CHECK_EQUAL( graphene::protocol::fee_parameters(
      graphene::protocol::asset_settle_cancel_operation::fee_params_t() ).which(), 42u );
   BOOST_CHECK_EQUAL( graphene::protocol::fee_parameters(
      graphene::protocol::limit_order_update_operation::fee_params_t() ).which(), 77u );
   BOOST_CHECK_EQUAL( graphene::protocol::fee_parameters(
      graphene::protocol::account_migrate_pq_operation::fee_params_t() ).which(), 79u );
}
```

- [ ] **Step 3: Run to verify it fails**

Run: `python3 tooling/check_operation_tags.py --check` and `./tests/chain_test --run_test=operation_tags_are_append_only --run_test=fee_parameter_tags_follow_the_operation_table`
Expected: FAIL, tag 42 is `unblind_to_pq_account_operation` and `asset_settle_cancel_operation` reports 43. The fee-parameter test fails the same way, which proves the stored fee schedule moved with the operation table.

- [ ] **Step 4: Move the two new operations to the end**

Delete the tag 42 line, keep the historical order, and append:
```cpp
/* 78 */ unblind_to_pq_account_operation,
/* 79 */ account_migrate_pq_operation
```

- [ ] **Step 5: Verify, then commit**

Run: `python3 tooling/check_operation_tags.py --check && ./tests/chain_test --run_test=operation_tags_are_append_only --run_test=fee_parameter_tags_follow_the_operation_table`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/operations.hpp \
        docs/operation-tags.csv tooling/dump_operation_tags.cpp tooling/check_operation_tags.py \
        tests/tests/serialization_tests.cpp
git commit -m "fix(protocol): move new operations to the end of the tag table"
```

### Task 1.6: Gated PQ fields on genesis-era structures

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/authority.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp` (`account_options`)
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/memo.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/block.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/witness.hpp`
- Modify: `repos/bitshares-core/libraries/net/include/graphene/net/core_messages.hpp`
- Modify: `repos/bitshares-core/libraries/net/core_messages.cpp:75-84`
- Modify: `repos/bitshares-core/libraries/net/node.cpp:1456-1480`
- Create: `repos/bitshares-core/tests/tests/wire_compat_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `authority::pq_key_auths` type `fc::pq_gated<std::flat_map<pq_public_key_type, weight_type>>`, last reflected field.
- `account_options::pq_memo_key` type `fc::pq_gated<pq_public_key_type>`, last reflected field.
- `memo_data::pq_ciphertext` type `fc::pq_gated<std::vector<char>>`, last reflected field.
- `signed_block_header::witness_pq_signature` type `fc::pq_gated<pq_signature_type>`, last reflected field.
- `witness_create_operation::new_pq_signing_key` and `witness_update_operation::new_pq_signing_key`, each `fc::pq_gated<pq_public_key_type>`, last field.
- `hello_message` returns to the upstream field order: `user_agent`, `core_protocol_version`, `inbound_address`, `inbound_port`, `outbound_port`, `node_public_key`, `signed_shared_secret` of type `fc::ecc::compact_signature`, `chain_id`, `user_data`. PQ handshake data moves into `user_data` under the keys `pq_version`, `pq_memo_key`, `pq_kem_ephemeral`, `pq_transcript_sig`.

**Why:** Every one of these structures has been serialized since genesis and is re-parsed from historical blocks and from the P2P wire. A field appended behind the gate is invisible to the legacy parser. A field inserted anywhere else shifts everything after it.

**Do not:** insert a PQ field next to a related field. Do not use `pq_gated` on a structure that did not exist before the fork; new structures carry plain fields. Do not change the reflected order of `hello_message`; restore the upstream order exactly.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( authority_legacy_bytes_unchanged_with_pq_keys_present )
{
   graphene::protocol::authority a, b;
   a.weight_threshold = b.weight_threshold = 1;
   a.key_auths[legacy_key()] = 1;
   b.key_auths[legacy_key()] = 1;
   b.pq_key_auths.value[ml_dsa_key()] = 1;
   fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy );
   BOOST_CHECK_EQUAL( fc::raw::pack( a ), fc::raw::pack( b ) );
}

BOOST_AUTO_TEST_CASE( memo_data_legacy_bytes_unchanged )
BOOST_AUTO_TEST_CASE( signed_block_header_legacy_bytes_unchanged )
BOOST_AUTO_TEST_CASE( witness_operations_legacy_bytes_unchanged )
BOOST_AUTO_TEST_CASE( hello_message_legacy_prefix_is_stable )
```

Each case packs a fixture with the PQ field empty and with it populated, under `legacy`, and asserts byte equality. The last case compares the first 200 bytes of a new hello against a checked-in upstream fixture.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `pq_key_auths` does not exist; `hello_message` prefix differs at the `signed_signature` field.

- [ ] **Step 3: Add the fields and revert the hello layout**

Append each gated field as the last member and add it last in `FC_REFLECT`. Update `authority::is_impossible()` and `num_auths()` to include `pq_key_auths.value` when valid. In `node.cpp`, keep `generate_hello_user_data()` and add the four PQ keys there, so old peers carry them opaquely.

- [ ] **Step 4: Run, then commit**

Run: `cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test && ./tests/chain_test --run_test=authority_legacy_bytes_unchanged_with_pq_keys_present --run_test=memo_data_legacy_bytes_unchanged --run_test=signed_block_header_legacy_bytes_unchanged --run_test=witness_operations_legacy_bytes_unchanged --run_test=hello_message_legacy_prefix_is_stable`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/authority.hpp libraries/protocol/include/graphene/protocol/types.hpp \
        libraries/protocol/include/graphene/protocol/memo.hpp libraries/protocol/include/graphene/protocol/block.hpp \
        libraries/protocol/include/graphene/protocol/witness.hpp libraries/net/include/graphene/net/core_messages.hpp \
        libraries/net/core_messages.cpp libraries/net/node.cpp tests/tests/wire_compat_tests.cpp tests/CMakeLists.txt
git commit -m "fix(protocol): append gated PQ fields without changing genesis-era bytes"
```

### Task 1.7: Shared wire fixture corpus

**Files:**
- Create: `tests/fixtures/wire/cases.json`
- Create: `tests/fixtures/wire/expected/*.hex`
- Create: `tooling/gen_wire_fixtures.js`
- Create: `tooling/gen_wire_fixtures.py`
- Create: `tooling/check_wire_fixtures.py`
- Modify: `repos/bitshares-core/tests/tests/wire_compat_tests.cpp`

**Interfaces:**
- Consumes: the legacy JS `Types.public_key` (33 bytes) and `Types.signature` (65 bytes) encoders, which still match upstream.
- Produces: a JSON corpus of typed cases and expected hex. Every C++, JS, and Python encoder must reproduce it byte for byte.

**Why:** One encoder agreeing with itself proves nothing. Two encoders written from the same C++ source, run in different languages, and agreeing byte for byte is evidence that the wire format is understood correctly.

**Do not:** generate the classical expected hex from the C++ codec. That makes the check circular. Classical cases come from the JS and Python encoders, which still match upstream.

- [ ] **Step 1: Define the corpus**

At least these cases: `authority_classical`, `authority_with_address`, `account_options_memo`, `memo_data_legacy`, `signed_transaction_legacy`, `signed_block_header_legacy`, `witness_create`, `witness_update`, `transfer`, `asset_settle_cancel`, `limit_order_update`, `account_migrate_pq`, `unblind_to_pq_account`.

- [ ] **Step 2: Generate expected hex from the two client encoders**

JS generates the classical cases. Python generates the same cases independently. The generator fails when the two disagree, which is the cross-check. New-only operations (`account_migrate_pq`, `unblind_to_pq_account`) are generated from the C++ codec after Task 1.5 and reviewed by hand.

- [ ] **Step 3: Write the failing C++ conformance test**

`BOOST_AUTO_TEST_CASE( wire_corpus_matches )` loads every case and every expected hex, packs with the C++ type, compares. A mismatch prints case name, expected hex, actual hex, and the first differing offset.

- [ ] **Step 4: Run, fix, then commit**

Run: `python3 tooling/check_wire_fixtures.py --check && ./tests/chain_test --run_test=wire_corpus_matches`
Expected: PASS for every case.
```bash
git add tests/fixtures/wire tooling/gen_wire_fixtures.js tooling/gen_wire_fixtures.py \
        tooling/check_wire_fixtures.py tests/tests/wire_compat_tests.cpp
git commit -m "test(protocol): add a shared legacy wire fixture corpus"
```

### Task 1.8: Format-keyed identifier caches

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/transaction.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/transaction.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/block.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/block.cpp`
- Modify: `repos/bitshares-core/tests/tests/wire_compat_tests.cpp`

**Interfaces:**
- `transaction::id()` returns the cached id when `_tx_id_format == fc::raw::get_pq_format()`, otherwise recomputes and stores the format.
- `signed_block_header::id()` does the same with `_block_id_format`.
- `signed_block_header::signee()` cache is keyed the same way.

**Why:** A cached id computed under one format and returned under another is a wrong id. TaPoS, block linkage and the API all read it. The cache must know which format produced it.

**Do not:** clear the cache on every call. That is correct but makes `id()` a hashing call in every block validation. Do not compare the format at each call site; the cache does it once, inside the type that owns it.

- [ ] **Step 1: Write the failing test**

```cpp
BOOST_AUTO_TEST_CASE( transaction_id_is_keyed_by_format )
{
   auto trx = make_trx_with_pq_authority_op();
   fc::raw::scoped_pq_format legacy( fc::raw::pq_format::legacy );
   auto id_legacy = trx.id();
   fc::raw::scoped_pq_format current( fc::raw::pq_format::current );
   auto id_current = trx.id();
   BOOST_CHECK( id_legacy != id_current );
   BOOST_CHECK_EQUAL( id_current, fresh_copy( trx ).id() );
}
```

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, both ids are equal because the first computation is cached.

- [ ] **Step 3: Add the format key**

Add `mutable fc::raw::pq_format _tx_id_format = fc::raw::pq_format::legacy;` next to `_tx_id_buffer`. Recompute in `id()` when the format differs. Apply the same pattern to `_block_id` and `_signee`.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=transaction_id_is_keyed_by_format`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/transaction.hpp libraries/protocol/transaction.cpp \
        libraries/protocol/include/graphene/protocol/block.hpp libraries/protocol/block.cpp \
        tests/tests/wire_compat_tests.cpp
git commit -m "fix(protocol): key transaction and block id caches by serialization format"
```

### Task 1.9: Serve historical items in their own format

**Files:**
- Modify: `repos/bitshares-core/libraries/chain/include/graphene/chain/database.hpp`
- Modify: `repos/bitshares-core/libraries/chain/database.cpp`
- Modify: `repos/bitshares-core/libraries/chain/db_block.cpp`
- Modify: `repos/bitshares-core/libraries/net/node.cpp`
- Create: `repos/bitshares-core/tests/tests/format_serving_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `fc::raw::pq_format database::serialization_format_for_block(uint32_t block_num) const`
- `signed_block database::fetch_block_for_serving(const block_id_type& id) const`, wrapped in `scoped_pq_format(serialization_format_for_block(num))`
- Every `get_item` path for blocks and transactions calls the serving function instead of packing under the caller's default.

**Why:** A node that serves a historical block under the current format hands its peer bytes that hash to a different block id. The peer rejects the block as unlinkable. Serving in the recorded format is what lets a mixed network sync.

**Do not:** read the format from the compile-time hardfork constant. Read the activation block number from chain state, so a private chain or a testnet with a different activation still serves correctly.

- [ ] **Step 1: Write the failing test**

```cpp
BOOST_AUTO_TEST_CASE( pre_activation_block_serves_legacy_bytes )
{
   // Build a private chain with 20 blocks before activation.
   // Record the hex of block 10 from the producer.
   // Force the serving thread to pq_format::current.
   // Fetch block 10 and compare bytes.
}
```

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, the served bytes carry the PQ tag byte.

- [ ] **Step 3: Implement the format selector**

The selector reads the activation block number from chain state, not the compile-time constant. Before the activation block it returns `legacy`, at or after it returns `current`.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pre_activation_block_serves_legacy_bytes`
Expected: PASS.
```bash
git add libraries/chain/include/graphene/chain/database.hpp libraries/chain/database.cpp \
        libraries/chain/db_block.cpp libraries/net/node.cpp \
        tests/tests/format_serving_tests.cpp tests/CMakeLists.txt
git commit -m "fix(chain): serve historical blocks and transactions in their recorded format"
```

### Task 1.10: Two-phase activation with a latched parameter

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/chain_parameters.cpp`
- Modify: `repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp`
- Modify: `repos/bitshares-core/libraries/chain/db_init.cpp`
- Modify: `repos/bitshares-core/libraries/chain/hardfork.d/CORE_PQ_1.hf`
- Modify: `repos/bitshares-core/libraries/net/node.cpp`
- Create: `repos/bitshares-core/tests/tests/activation_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `chain_parameters::ext` gains `optional<bool> pq_serialization_active;` as the last field, so existing extension indices do not move.
- `bool database::is_pq_serialization_active() const` reads the latched parameter, falling back to `head_block_time() >= HARDFORK_BTS_PQ_1_TIME` only when the parameter is unset and the floor has passed. Once true it never returns false.
- `std::string database::format_fingerprint() const` returns `legacy` or `pq1`.
- `hello_message.user_data["pq_format"]` carries the fingerprint. A peer with a different fingerprint and `pq_required=true` is rejected with `pq_format_mismatch` rather than `unlinkable_block_exception`.

**Why:** A single block number cannot switch a live network. Nodes upgrade at different times, and a node that flips format one block before its peer serves an unreadable block. The latch makes the switch a parameter that stays on once set.

**Do not:** allow the parameter to be cleared, downgraded, or defaulted to `true`. A cleared latch reopens the replay break the rest of Phase 1 fixes.

- [ ] **Step 1: Write the failing tests**

```cpp
BOOST_AUTO_TEST_CASE( committee_cannot_clear_the_latch )
BOOST_AUTO_TEST_CASE( unset_parameter_before_the_floor_stays_legacy )
BOOST_AUTO_TEST_CASE( activation_window_block_serves_legacy_before_latch )
BOOST_AUTO_TEST_CASE( mismatched_fingerprint_is_explicit )
```

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `pq_serialization_active` does not exist.

- [ ] **Step 3: Implement the parameter and the latch**

Add the field at the end of `ext`. In the committee parameter evaluator, reject `false` or a cleared value once the stored value is `true`, with `pq_serialization_latch`. Initialize from genesis `initial_parameters.extensions` when present.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=activation_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/chain_parameters.hpp libraries/protocol/chain_parameters.cpp \
        libraries/chain/committee_member_evaluator.cpp libraries/chain/db_init.cpp \
        libraries/chain/hardfork.d/CORE_PQ_1.hf libraries/net/node.cpp \
        tests/tests/activation_tests.cpp tests/CMakeLists.txt
git commit -m "feat(chain): two-phase activation with a latched format parameter"
```

### Phase 1 gate

All of these must be true before Phase 2 starts:

- `chain_test` builds and runs the full suite.
- `check_operation_tags.py --check` passes.
- `wire_corpus_matches` passes for every case on C++, JS, and Python.
- `transaction_id_is_keyed_by_format` and `pre_activation_block_serves_legacy_bytes` pass.
- `activation_*` passes.
- A private chain of 1,000 pre-activation blocks replays and serves byte-identically.

## Phase 2: The PQ authority path

Phase 2 makes a PQ key able to authorize a transaction and a PQ witness able to sign a block. The phase gate is AX-R7, AX-R8, AX-R9, AX-R12, and AX-R13.

### Task 2.1: Dual verifier with disagreement telemetry

**Files:**
- Create: `repos/bitshares-core/libraries/fc/include/fc/crypto/pq_verifier.hpp`
- Create: `repos/bitshares-core/libraries/fc/src/crypto/pq_verifier.cpp`
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/mldsa.cpp`
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/mlkem.cpp`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/pq_dual_verifier_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt`

**Interfaces:**
- `namespace fc::pq`
  - `struct verify_result { bool primary; bool secondary; bool agree() const; }`
  - `verify_result verify_mldsa87(const mldsa87_public_key&, const std::vector<char>& msg, const std::vector<char>& sig)`
  - `bool verify_mlkem1024_ct(const mlkem_encapsulation_key&, const mlkem_ciphertext&, const std::array<unsigned char,32>& expected_ss)`
  - `uint64_t verifier_disagreement_count()`
  - `void reset_verifier_disagreement_count()`
  - `bool dual_verification_available()`
- Compile flag `FC_PQ_REQUIRE_DUAL_VERIFIER`. When set, a missing second backend is a compile error. `witness_node` refuses to produce blocks when `dual_verification_available()` is false.

**Why:** A single implementation of a signature check is a single point of silent failure. Two independently written backends that agree is strong evidence the check is correct; a disagreement is a bug you must see before a block is produced.

**Do not:** choose one backend with `#if` and drop the other. Do not make the second backend optional in a consensus build. Do not let a disagreement pass silently; it is an error-level log and a counter.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( both_backends_agree_on_kat )` runs the ACVP vectors through both. `BOOST_AUTO_TEST_CASE( injected_fault_is_detected )` flips one bit in the secondary path through `detail::inject_fault(fault_kind::secondary_mldsa)`, asserts `agree() == false` and the counter increments. `BOOST_AUTO_TEST_CASE( consensus_build_requires_two_backends )` asserts `dual_verification_available()` under the flag.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, header missing.

- [ ] **Step 3: Implement the dispatcher**

Compile both backends into the same binary. Do not select one with `#if`. The primary is the vendored pinned C implementation. The secondary is OpenSSL 3.5 or AWS-LC, statically linked. Export the counter through `database_api::get_node_health` and log at error level on a nonzero value.

- [ ] **Step 4: Run, then commit**

Run: `./libraries/fc/tests/all_tests --run_test=pq_dual_*`
Expected: PASS, including the injected fault.
```bash
git add libraries/fc/include/fc/crypto/pq_verifier.hpp libraries/fc/src/crypto/pq_verifier.cpp \
        libraries/fc/src/crypto/mldsa.cpp libraries/fc/src/crypto/mlkem.cpp \
        libraries/fc/tests/crypto/pq_dual_verifier_test.cpp libraries/fc/tests/CMakeLists.txt
git commit -m "feat(fc): verify PQ signatures with two independent backends and count disagreements"
```

### Task 2.2: Signature store, digest binding and budget checks

**Files:**
- Create: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_authorization.hpp`
- Create: `repos/bitshares-core/libraries/protocol/pq_authorization.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/transaction.cpp`
- Create: `repos/bitshares-core/tests/tests/pq_signature_store_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `class pq_signature_store`
  - `pq_signature_store(const signed_transaction&, const chain_id_type&, uint32_t max_signatures, uint32_t max_bytes)`
  - `bool verify(const pq_public_key_type& key) const`, cached per key id; returns true only when one signature matches the key, the tag, the exact length, and the bound digest.
  - `bool over_budget() const`
  - `size_t size() const`
- Hybrid PQ-leg digest: `SHA-256( "BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id )`.
- Cheap order at construction: count cap, byte cap, tag validity, exact length, duplicate key_ref rejection. Cryptographic verification happens only inside `verify()`.

**Why:** An attacker chooses the signature count and the key references. Checking cheap structure before expensive crypto is the difference between a rejected transaction and a stalled node.

**Do not:** resolve authority membership here. Do not verify the same key twice. Do not make the store depend on chain state; it sees only the transaction, the chain id and the caps.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( over_length_rejected_before_verify )` uses a counting backend and asserts zero verification calls. `BOOST_AUTO_TEST_CASE( duplicate_key_ref_rejected )`. `BOOST_AUTO_TEST_CASE( ten_thousand_signatures_rejected_cheaply )` builds a 200-byte transaction with 10,000 declared signatures and asserts rejection under 1 ms. `BOOST_AUTO_TEST_CASE( hybrid_leg_binds_the_classical_signature )` flips one classical byte and asserts the PQ leg no longer verifies.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, store missing.

- [ ] **Step 3: Implement the store**

Resolve nothing against the authority here. The store answers only "is there a valid signature for this key". Authority membership is checked by Task 2.3.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pq_signature_store_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/pq_authorization.hpp libraries/protocol/pq_authorization.cpp \
        libraries/protocol/transaction.cpp tests/tests/pq_signature_store_tests.cpp tests/CMakeLists.txt
git commit -m "feat(protocol): add a key-referenced PQ signature store with cheap rejection"
```

### Task 2.3: Authority checking over `pq_key_auths`

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/transaction.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/transaction.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/authority.hpp`
- Modify: `repos/bitshares-core/libraries/chain/db_block.cpp`
- Modify: `repos/bitshares-core/libraries/chain/proposal_object.cpp`
- Create: `repos/bitshares-core/tests/tests/pq_authority_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- Append `const pq_signature_store* pq_sigs = nullptr` as the last parameter of the free `verify_authority`. Its current parameter list ends with `allow_committee`, `active_approvals`, `owner_approvals`, so this is an append, not a reorder.
- Append the same defaulted parameter to `signed_transaction::verify_authority`. Its current list ends with `max_recursion = GRAPHENE_MAX_SIG_CHECK_DEPTH`.
- Every existing call site compiles unchanged because the new parameter has a default. A call site that needs PQ checking passes the store explicitly.
- `struct required_signatures { flat_set<public_key_type> classical; flat_set<pq_public_key_type> pq; }`.
- `required_signatures signed_transaction::get_required_signatures_pq(...)` and `minimize_required_signatures_pq(...)`.
- `authority_checker` gains `const pq_signature_store* _pq_sigs` and calls `_pq_sigs->verify(key)` for each entry in `pq_key_auths`.

**Why:** This is the task that makes a PQ key able to spend funds. Until the checker consults `pq_key_auths`, a PQ-only account cannot authorize anything, and a mixed account is silently satisfied by its classical half alone.

**Do not:** let a PQ signature satisfy a classical key slot or the reverse. Do not reorder or rename an existing parameter. Do not add the PQ weights to the classical weight total before the threshold check on each family.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( pq_only_account_transfers_with_zero_classical_signatures )`. `BOOST_AUTO_TEST_CASE( hybrid_with_wrong_pq_leg_is_rejected )`. `BOOST_AUTO_TEST_CASE( pq_key_not_in_authority_is_rejected )`. `BOOST_AUTO_TEST_CASE( pq_signature_does_not_satisfy_a_classical_key_slot )`. `BOOST_AUTO_TEST_CASE( mixed_authority_satisfied_by_classical_alone_is_accepted_but_flagged )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `pq_key_auths` is never consulted and the PQ-only account reports "missing authority".

- [ ] **Step 3: Implement the checker path**

Weight accounting adds classical and PQ weights independently. A hybrid signature contributes its classical leg as a normal classical signature and its PQ leg as a PQ signature over the same digest. A PQ key contributes only to `pq_key_auths`. Cache the verification result per key id for the duration of one transaction.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pq_authority_* --run_test=pq_only_account_transfers_with_zero_classical_signatures`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/transaction.hpp libraries/protocol/transaction.cpp \
        libraries/protocol/include/graphene/protocol/authority.hpp libraries/chain/db_block.cpp \
        libraries/chain/proposal_object.cpp tests/tests/pq_authority_tests.cpp tests/CMakeLists.txt
git commit -m "feat(protocol): verify PQ authorities end to end"
```

### Task 2.4: PQ witness signing and block validation

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/block.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/block.cpp`
- Modify: `repos/bitshares-core/libraries/chain/include/graphene/chain/witness_object.hpp`
- Modify: `repos/bitshares-core/libraries/chain/witness_evaluator.cpp`
- Modify: `repos/bitshares-core/libraries/chain/db_block.cpp`
- Modify: `repos/bitshares-core/libraries/chain/db_init.cpp`
- Modify: `repos/bitshares-core/libraries/chain/include/graphene/chain/database.hpp`
- Create: `repos/bitshares-core/tests/tests/pq_witness_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `void signed_block_header::sign_pq(const fc::mldsa87_private_key&)`, writing `witness_pq_signature.value`.
- `bool signed_block_header::validate_pq_signee(const pq_public_key_type& expected) const`.
- `witness_object` gains `fc::optional<pq_public_key_type> pq_signing_key;`.
- `chain_parameters.ext.chainbase_schema_version` bumps to 2. Opening a version 1 database fails with `database_requires_replay` instead of reading garbage.

**Why:** A witness that holds a PQ key must sign with it, or the chain's strongest signer is not actually protected. The block signature is also the one place where a legacy ECDSA signature can be replayed against a PQ authority.

**Do not:** let a witness with a PQ key fall back to a classical-only block after it has signed one PQ block. Do not reuse the classical digest for the PQ leg. Do not leave `_signee` or `_block_id` cached after `sign_pq`.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( classically_signed_block_from_pq_witness_is_rejected )`. `BOOST_AUTO_TEST_CASE( pq_signed_block_validates_with_the_pq_key )`. `BOOST_AUTO_TEST_CASE( witness_without_pq_key_still_signs_classically_before_deadline )`. `BOOST_AUTO_TEST_CASE( schema_version_one_database_requires_replay )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, no PQ block signature field.

- [ ] **Step 3: Implement**

The block digest for the PQ leg is domain-separated and binds both legs: `SHA-256("BTS-PQ-BLOCK/v1" || chain_id || block_header_digest || witness_signature_bytes || witness_pq_key_id)`. `sign_pq` and `sign` reset `_signee` and `_block_id` after writing, so a reused header object cannot serve a stale cache. `db_block.cpp` requires the PQ leg when the witness object holds a PQ key and the activation parameter is latched. P2P broadcast wraps the block in `scoped_pq_format(current)` once latched.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pq_witness_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/block.hpp libraries/protocol/block.cpp \
        libraries/chain/include/graphene/chain/witness_object.hpp libraries/chain/witness_evaluator.cpp \
        libraries/chain/db_block.cpp libraries/chain/db_init.cpp libraries/chain/include/graphene/chain/database.hpp \
        tests/tests/pq_witness_tests.cpp tests/CMakeLists.txt
git commit -m "feat(chain): sign and validate blocks with a PQ witness key"
```

### Task 2.5: Authority classification and the Gate G2 metric

**Files:**
- Create: `repos/bitshares-core/libraries/chain/include/graphene/chain/pq_migration.hpp`
- Create: `repos/bitshares-core/libraries/chain/pq_migration.cpp`
- Modify: `repos/bitshares-core/libraries/app/database_api.cpp`
- Modify: `repos/bitshares-core/libraries/app/include/graphene/app/database_api.hpp`
- Create: `repos/bitshares-core/tests/tests/pq_migration_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `enum class authority_class { classical_only, mixed, pq_only, and_hybrid };`
- `authority_class classify_authority(const authority&)`.
- `struct pq_migration_stats { uint64_t classical_only_count, mixed_count, pq_only_count, and_hybrid_count; share_type classical_only_value, mixed_value, pq_only_value, and_hybrid_value; }`.
- `pq_migration_stats database_api::get_pq_migration_stats() const`.

Classification: `classical_only` when no PQ keys and classical weight reaches threshold; `mixed` when PQ keys exist and classical weight reaches threshold; `pq_only` when PQ weight reaches threshold; `and_hybrid` when neither alone reaches threshold and the sum does.

**Why:** Gate G2 is a value metric. A dashboard that double-counts or misclassifies lets the fork proceed with less migrated value than the gate claims.

**Do not:** add a `pq_capable` class. Do not count `mixed` value as migrated. Do not count account count when the gate is stated in value.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( all_mixed_chain_reports_zero_migrated )`. `BOOST_AUTO_TEST_CASE( classes_sum_to_total_value )`. `BOOST_AUTO_TEST_CASE( pq_only_and_and_hybrid_count_as_migrated )`. `BOOST_AUTO_TEST_CASE( address_auths_do_not_change_the_class )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, API method missing.

- [ ] **Step 3: Implement the four-class function**

The spec already carries the four-class definition as of revision 1.1. Implement it exactly: `classical_only`, `mixed`, `pq_only`, `and_hybrid`. Do not add a `pq_capable` enumerator; it has no distinct state.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pq_migration_*`
Expected: PASS.
```bash
git add libraries/chain/include/graphene/chain/pq_migration.hpp libraries/chain/pq_migration.cpp \
        libraries/app/database_api.cpp libraries/app/include/graphene/app/database_api.hpp \
        tests/tests/pq_migration_tests.cpp tests/CMakeLists.txt
git commit -m "feat(chain): classify authorities and report Gate G2 migration value"
```

### Task 2.6: Refuse and migrate current address authorities

**Files:**
- Modify: `repos/bitshares-core/libraries/chain/account_evaluator.cpp:442-485`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/account.hpp`
- Modify: `repos/bitshares-core/libraries/protocol/account.cpp`
- Modify: `repos/bitshares-core/libraries/wallet/wallet.cpp`
- Create: `repos/bitshares-core/tests/tests/pq_address_auth_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `account_migrate_pq_operation` gains `bool migrate_address_auths = false` as the last reflected field. The operation is new, so no gated wrapper is needed, but its field order is fixed from the first release.
- The evaluator refuses when the account's current `active` or `owner` authority has a non-empty `address_auths` and the flag is false, with `pq_migration_address_auths_present`.
- When the flag is true, the evaluator requires every address in the current authority to equal the derived address of some key in the replacement authority's `key_auths`, and requires the replacement `address_auths` to be empty. A public key cannot be recovered from an address hash, so the owner must supply the keys in the replacement authority. Weights and threshold come from that replacement and the test asserts they match the old ones.

**Why:** A silent drop of an address authority lowers the number of keys needed to spend the account. That is a theft path disguised as a migration.

**Do not:** set `migrate_address_auths` to `true` by default. Do not drop an address authority you cannot convert. Refuse and report the account instead.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( account_with_address_authority_is_refused )`. `BOOST_AUTO_TEST_CASE( address_migration_preserves_weight_and_threshold )`. `BOOST_AUTO_TEST_CASE( signature_from_the_address_co_signer_is_still_required_after_migration )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, migration silently drops the address authority and the account becomes spendable by fewer keys.

- [ ] **Step 3: Implement, then commit**

Run: `./tests/chain_test --run_test=pq_address_auth_*`
Expected: PASS.
```bash
git add libraries/chain/account_evaluator.cpp libraries/protocol/include/graphene/protocol/account.hpp \
        libraries/protocol/account.cpp libraries/wallet/wallet.cpp \
        tests/tests/pq_address_auth_tests.cpp tests/CMakeLists.txt
git commit -m "fix(chain): refuse and explicitly migrate address authorities"
```

### Task 2.7: API compatibility and PQ-aware discovery

**Files:**
- Modify: `repos/bitshares-core/libraries/app/database_api.cpp`
- Modify: `repos/bitshares-core/libraries/app/include/graphene/app/database_api.hpp`
- Modify: `repos/bitshares-core/libraries/wallet/wallet.cpp`
- Modify: `repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet.hpp`
- Modify: `repos/bitshares-core/libraries/chain/fee_schedule.cpp`
- Create: `tooling/check_api_arity.py`
- Create: `docs/api-baseline.json`
- Create: `repos/bitshares-core/tests/tests/api_arity_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- New methods, never changed ones: `get_required_signatures_pq`, `get_potential_signatures_pq`, `verify_account_authority_pq`, `create_witness_pq`, `update_witness_pq`.
- `get_required_fees` computes the size under `database::serialization_format_for_block(head_block_num() + 1)`.
- `broadcast_transaction_with_callback` registers under the id computed with the format the chain will use.
- Wallet weight accumulator uses `uint64_t`.

**Why:** A client that quotes one fee and a chain that charges another loses the user's transaction. A client that cannot discover PQ signing keys cannot build a valid PQ transaction at all.

**Do not:** change the name or argument count of a published API method. Add a `_pq` variant instead. Do not widen the weight accumulator to `BigInt` in C++; `uint64_t` is the chain's type.

- [ ] **Step 1: Write the failing tests**

`check_api_arity.py` diffs every reflected method name and argument count against `docs/api-baseline.json`, which is generated from commit `28b4bd51`. It fails on a removed method, a renamed argument, or a changed count. C++ tests: `BOOST_AUTO_TEST_CASE( quoted_fee_matches_the_fee_the_chain_charges )`, `BOOST_AUTO_TEST_CASE( weight_sum_above_65535_does_not_wrap )`, `BOOST_AUTO_TEST_CASE( third_party_client_discovers_required_pq_keys )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, the fee quote uses the legacy size while the chain charges the PQ size.

- [ ] **Step 3: Implement, then commit**

Run: `python3 tooling/check_api_arity.py --check && ./tests/chain_test --run_test=quoted_fee_matches*`
Expected: PASS.
```bash
git add libraries/app/database_api.cpp libraries/app/include/graphene/app/database_api.hpp \
        libraries/wallet/wallet.cpp libraries/wallet/include/graphene/wallet/wallet.hpp \
        libraries/chain/fee_schedule.cpp tooling/check_api_arity.py docs/api-baseline.json \
        tests/tests/api_arity_tests.cpp tests/CMakeLists.txt
git commit -m "fix(api): preserve published arity and add PQ-aware discovery methods"
```

### Phase 2 gate

- AX-R7, AX-R8, AX-R9, AX-R12, and AX-R13 pass.
- A PQ-only account transfers with zero classical signatures on a private chain.
- A classically signed block from a PQ witness is rejected.
- The migration dashboard sums to total value.

## Phase 3: Data paths, anchor and governance

The phase gate is AX-R10, AX-R11, AX-R14, AX-R17, AX-R21, and AX-R22.

### Task 3.1: PQ memo format

**Files:**
- Create: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_memo.hpp`
- Create: `repos/bitshares-core/libraries/protocol/pq_memo.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/memo.hpp`
- Modify: `repos/bitshares-core/libraries/wallet/wallet.cpp`
- Modify: `repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet.hpp`
- Create: `repos/bitshares-core/tests/tests/pq_memo_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `struct pq_memo_envelope { uint8_t version = 1; fc::sha256 recipient_key_id; fc::sha256 sender_key_id; mlkem_ciphertext kem_ct; std::array<unsigned char,12> nonce; std::vector<char> aead_ct; }`.
- `void memo_data::set_pq_message(const pq_public_key_type& recipient, const fc::mldsa87_private_key& sender, const std::string& msg)`.
- `std::string memo_data::get_pq_message(const fc::mldsa87_private_key& recipient, const pq_public_key_type& sender) const`.
- `wallet_api::set_pq_memo_key()` persists the secret to the wallet file before broadcasting the account update.
- `wallet_api::get_pq_memo_key()` and `import_pq_memo_key()` report an own key as own.

**Why:** A memo encrypted to a recipient's PQ key cannot be opened by anyone who holds only the classical key. If encryption fails and the code falls back to the classical path, the sender believes the memo is PQ-protected when it is not.

**Do not:** catch an encryption exception and continue with the classical path. Fail the operation. Do not select the hybrid path before the latch is set.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( pq_memo_round_trips )`. `BOOST_AUTO_TEST_CASE( encryption_failure_never_falls_back_to_classical )`. `BOOST_AUTO_TEST_CASE( legacy_recipient_derives_a_byte_identical_aes_key )`. `BOOST_AUTO_TEST_CASE( sender_can_read_its_own_sent_memo )` via the local copy path. `BOOST_AUTO_TEST_CASE( hybrid_path_is_not_selected_before_activation )`. `BOOST_AUTO_TEST_CASE( foreign_implementation_recovers_plaintext_from_the_vector )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `pq_ciphertext` is never written.

- [ ] **Step 3: Implement fail-closed**

Wrap the encryption call: any exception propagates and the operation fails. Select the classical path only when the recipient has no PQ memo key. Check `database::is_pq_serialization_active()` before selecting the hybrid path.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=pq_memo_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/pq_memo.hpp libraries/protocol/pq_memo.cpp \
        libraries/protocol/include/graphene/protocol/memo.hpp libraries/wallet/wallet.cpp \
        libraries/wallet/include/graphene/wallet/wallet.hpp tests/tests/pq_memo_tests.cpp tests/CMakeLists.txt
git commit -m "feat(protocol): add a fail-closed PQ memo envelope"
```

### Task 3.2: Bidirectional P2P KEM

**Files:**
- Modify: `repos/bitshares-core/libraries/net/stcp_socket.cpp`
- Modify: `repos/bitshares-core/libraries/net/include/graphene/net/stcp_socket.hpp`
- Modify: `repos/bitshares-core/libraries/net/node.cpp`
- Create: `repos/bitshares-core/tests/tests/p2p_pq_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- Handshake version `v2`: initiator sends `ML-KEM-1024` ciphertext to the responder key from `user_data["pq_memo_key"]`, responder replies with its own ciphertext to the initiator key, both sides derive `HKDF-SHA-384(ikm = ecdh_secret || ss_i2r || ss_r2i, salt = transcript_hash, info = "BTS-PQ-P2P/v1")` with the two shared secrets ordered by the lexicographic order of the two public keys.
- `bool stcp_socket::pq_negotiated() const`.
- Config `pq_required`. When true and the peer cannot do v2, the connection is closed with `pq_required_but_peer_is_legacy`.

**Why:** One-directional key establishment lets a passive attacker who later gets the responder's long-term key recover every recorded session. Both directions must contribute a secret the attacker does not have.

**Do not:** mix the two shared secrets in peer-arrival order. Order them by public key bytes, as the interface states, so both sides compute the same transcript. Do not hash a secret you have not length-checked.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( both_peers_derive_the_same_key )` asserts the initiator and responder key bytes are equal. `BOOST_AUTO_TEST_CASE( direction_order_does_not_matter )` swaps which peer is initiator. `BOOST_AUTO_TEST_CASE( legacy_peer_stays_connected_when_pq_not_required )`. `BOOST_AUTO_TEST_CASE( legacy_peer_is_refused_when_pq_required )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, only one ECDH secret is derived and the two directions disagree.

- [ ] **Step 3: Implement version negotiation**

The v1 frame stays byte-identical. The v2 frame starts with a version byte that v1 code never emits in that position, so a legacy peer rejects it cleanly. A v2 peer that sees no version byte treats the peer as v1.

- [ ] **Step 4: Run, then commit**

Run: `./tests/chain_test --run_test=p2p_pq_*`
Expected: PASS.
```bash
git add libraries/net/stcp_socket.cpp libraries/net/include/graphene/net/stcp_socket.hpp \
        libraries/net/node.cpp tests/tests/p2p_pq_tests.cpp tests/CMakeLists.txt
git commit -m "feat(net): bidirectional ML-KEM handshake with explicit downgrade refusal"
```

### Task 3.3: Canonical state hash and history anchor

**Files:**
- Create: `docs/BSIP-145-state-hash.md`
- Modify: `repos/bitshares-core/libraries/chain/include/graphene/chain/database.hpp`
- Modify: `repos/bitshares-core/libraries/chain/database.cpp`
- Modify: `repos/bitshares-core/libraries/chain/db_block.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/block.hpp`
- Create: `tooling/state_hash_reference.py`
- Create: `repos/bitshares-core/tests/tests/state_hash_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `fc::sha256 database::compute_state_hash() const`, iterating protocol space `1.x.x` then implementation space `2.x.x`, in object-type order then id order, with the exclusion table from BSIP-145.
- `fc::sha256 database::compute_v1_history_root(uint32_t first_block, uint32_t last_block) const`.
- `signed_block_header` gains `fc::pq_gated<state_anchor_ext> state_anchor;` as the last reflected field, emitted in the first PQ-signed block at least ten minutes after activation.

**Why:** A snapshot lets a new node start without replaying every PQ-signed block. Without a committed hash of the state at a block, the node cannot prove the snapshot is the same chain it claims to be.

**Do not:** include history or undo rows in the hash. Do not include the anchor itself. Do not let the Python reference and the C++ implementation share code; they are two independent implementations or the check proves nothing.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( two_serializers_agree_on_mainnet_snapshot )` compares the C++ hash to `tooling/state_hash_reference.py` over an exported snapshot. `BOOST_AUTO_TEST_CASE( excluded_objects_do_not_change_the_hash )` adds history rows and asserts the hash is stable. `BOOST_AUTO_TEST_CASE( snapshot_plus_anchor_reaches_full_replay_head )`.

- [ ] **Step 2: Run to verify it fails**

Expected: FAIL, `compute_state_hash` missing.

- [ ] **Step 3: Implement and commit**

Run: `./tests/chain_test --run_test=state_hash_*`
Expected: PASS.
```bash
git add docs/BSIP-145-state-hash.md libraries/chain/include/graphene/chain/database.hpp libraries/chain/database.cpp \
        libraries/chain/db_block.cpp libraries/protocol/include/graphene/protocol/block.hpp \
        tooling/state_hash_reference.py tests/tests/state_hash_tests.cpp tests/CMakeLists.txt
git commit -m "feat(chain): add a canonical state hash and post-quantum history anchor"
```

### Task 3.4: Governance invariants

**Files:**
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp`
- Modify: `repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp`
- Modify: `repos/bitshares-core/libraries/chain/account_evaluator.cpp`
- Create: `repos/bitshares-core/tests/tests/governance_invariant_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `chain_parameters::ext` gains `optional<uint32_t> disabled_pq_schemes;` as a bit set over `pq_public_key_type` tags, appended last.
- `void validate_pq_governance_change(const chain_parameters& next, const chain_parameters& current, bool after_sunset)` throws on each forbidden transition.

**Why:** Committee and witness votes are a legitimate path to a parameter change. Without a floor in the evaluator, a majority can disable the last PQ family and make every PQ-only account unspendable.

**Do not:** check the floor only in the wallet or the API. The evaluator is consensus. Do not make the check depend on the head block time beyond the stated `after_sunset` flag.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( last_approved_pq_family_cannot_be_disabled )`. `BOOST_AUTO_TEST_CASE( ecdsa_only_authority_cannot_be_reenabled_after_sunset )`. `BOOST_AUTO_TEST_CASE( disabling_a_scheme_does_not_strand_funds )`. `BOOST_AUTO_TEST_CASE( permitted_agility_change_still_succeeds )`. Each runs a unanimous witness vote on a private chain and asserts the evaluator result.

- [ ] **Step 2: Run, then implement, then commit**

Run: `./tests/chain_test --run_test=governance_invariant_*`
Expected: PASS.
```bash
git add libraries/protocol/include/graphene/protocol/chain_parameters.hpp libraries/chain/committee_member_evaluator.cpp \
        libraries/chain/account_evaluator.cpp tests/tests/governance_invariant_tests.cpp tests/CMakeLists.txt
git commit -m "feat(chain): enforce crypto-agility floors against parameter votes"
```

### Task 3.5: ECDSA canary

**Files:**
- Create: `docs/BSIP-149-canary.md`
- Create: `tooling/pq_canary.py`
- Create: `tooling/tests/test_pq_canary.py`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp`
- Modify: `repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp`
- Modify: `repos/bitshares-core/libraries/chain/hardfork.d/CORE_PQ_1.hf`

**Interfaces:**
- Published seed and expected canary signature in `docs/BSIP-149-canary.md`.
- `chain_parameters::ext` gains `optional<bool> pq_emergency_sunset;` last.
- Setting the emergency flag advances the sunset time to the next maintenance interval and cannot be cleared.

**Why:** The canary is the only public, reproducible evidence that the classical curve is broken and the emergency path is justified. Without it, an emergency sunset looks like a governance whim.

**Do not:** derive the canary signature from a secret. The published seed and the expected signature are public by design. Do not make the emergency flag clearable.

- [ ] **Step 1: Write the failing test**

`test_pq_canary.py` reproduces the canary signature from the published seed alone and compares it to the published vector. A second test asserts the emergency parameter cannot be cleared after it is set.

- [ ] **Step 2: Run, then implement, then commit**

Run: `python3 -m pytest tooling/tests/test_pq_canary.py -q`
Expected: PASS.
```bash
git add docs/BSIP-149-canary.md tooling/pq_canary.py tooling/tests/test_pq_canary.py \
        libraries/protocol/include/graphene/protocol/chain_parameters.hpp libraries/chain/committee_member_evaluator.cpp \
        libraries/chain/hardfork.d/CORE_PQ_1.hf
git commit -m "feat(chain): add a reproducible ECDSA canary and emergency sunset flag"
```

### Task 3.6: Hash-family separation

**Files:**
- Create: `libraries/fc/include/fc/crypto/hash_family.hpp`
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/sha.cpp` (audit only)
- Modify: `repos/bitshares-core/libraries/protocol/confidential.cpp`
- Modify: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/confidential.hpp`
- Create: `tooling/audit_consensus_hashes.py`
- Create: `repos/bitshares-core/tests/tests/hash_family_tests.cpp`
- Modify: `repos/bitshares-core/tests/CMakeLists.txt`

**Interfaces:**
- `enum class hash_family { sha2, sha3 };`
- `std::vector<char> commitment_hash(const std::vector<char>& data, hash_family family, hash_family other)` returns both digests, domain-separated and concatenated.
- `audit_consensus_hashes.py` lists every `sha1`, `sha224`, and `ripemd160` call site under `libraries/chain`, `libraries/protocol`, and `libraries/fc/src/crypto`, with an allow list for block id, checksum, and legacy compatibility.

**Why:** A commitment that rests on one hash family is broken by one cryptanalytic advance. A PQ scheme paired with a weak hash inherits the weak hash's collision bound.

**Do not:** delete a legacy hash call site that block ids or checksums depend on. Add it to the allow list with a reason. Do not invent a new hash; use SHA-256 and SHA3-256 from the existing library.

- [ ] **Step 1: Write the failing test**

`BOOST_AUTO_TEST_CASE( recovery_commitment_uses_two_families )` asserts a commitment changes when either family changes. `BOOST_AUTO_TEST_CASE( slhdsa_sha2_pairing_uses_sha3_commitments )`. The audit script starts red on any unlisted call site.

- [ ] **Step 2: Run, then implement, then commit**

Run: `python3 tooling/audit_consensus_hashes.py --check && ./tests/chain_test --run_test=hash_family_*`
Expected: PASS with every remaining call site justified in the allow list.
```bash
git add libraries/fc/include/fc/crypto/hash_family.hpp libraries/fc/src/crypto/sha.cpp \
        libraries/protocol/confidential.cpp libraries/protocol/include/graphene/protocol/confidential.hpp \
        tooling/audit_consensus_hashes.py tests/tests/hash_family_tests.cpp tests/CMakeLists.txt
git commit -m "feat(protocol): separate hash families for PQ commitments and audit legacy hashes"
```

### Task 3.7: Argon2id tiers and cross-language vectors

**Files:**
- Modify: `repos/bitshares-core/libraries/fc/include/fc/crypto/argon2id.hpp`
- Modify: `repos/bitshares-core/libraries/fc/src/crypto/argon2id.cpp`
- Create: `docs/fixtures/kdf/argon2id_vectors.json`
- Modify: `repos/bitshares-js/lib/ecc/src/hash.js` or the wallet v2 module
- Modify: `repos/python-bitshares/bitsharesbase/pq/brainkey.py`
- Create: `tooling/gen_kdf_vectors.py`
- Create: `repos/bitshares-core/libraries/fc/tests/crypto/argon2id_tier_test.cpp`
- Modify: `repos/bitshares-core/libraries/fc/tests/CMakeLists.txt`

**Interfaces:**
- `fc::argon2id_hash(const std::string& password, const std::string& salt, argon2_tier tier)` with tiers `light` (64 MiB, t=3, p=1) and `high` (256 MiB, t=3, p=1).
- Account-bound salt: `"BTS-PQ-LIGHT/v1/" || account_name` for light, `"BTS-PQ-HIGH/v1/" || account_name` for high.
- `bool entropy_meets_floor(const std::string& password, unsigned bits)` with 80 bits for the high tier.

**Why:** A wallet file's only defense against offline guessing is the cost of the KDF. One tier sized for a phone protects nothing on a desktop, and one sized for a desktop locks out a phone.

**Do not:** change the Argon2id parameters to make a test run faster. Use the light tier in the test. Do not ship a vector generated by one language and called cross-language evidence; each language must generate its own from the same inputs.

- [ ] **Step 1: Write the failing tests**

`BOOST_AUTO_TEST_CASE( light_and_high_tiers_produce_different_seeds )`. `BOOST_AUTO_TEST_CASE( same_password_different_accounts_produce_different_seeds )`. `BOOST_AUTO_TEST_CASE( weak_password_is_rejected_for_high_tier )`. `BOOST_AUTO_TEST_CASE( openssl_backend_does_not_throw )`. Cross-language: C++, JS, and Python reproduce every vector in `argon2id_vectors.json`.

- [ ] **Step 2: Run, then implement, then commit**

Run: `./libraries/fc/tests/all_tests --run_test=argon2id_*`
Expected: PASS.
```bash
git add libraries/fc/include/fc/crypto/argon2id.hpp libraries/fc/src/crypto/argon2id.cpp \
        docs/fixtures/kdf/argon2id_vectors.json tooling/gen_kdf_vectors.py \
        libraries/fc/tests/crypto/argon2id_tier_test.cpp libraries/fc/tests/CMakeLists.txt
git commit -m "feat(fc): add Argon2id tiers, account-bound salts and an entropy floor"
```

### Phase 3 gate

- AX-R10 passes: two independent serializers agree on the state hash for a mainnet snapshot, and a node syncing from a snapshot plus anchor reaches the full-replay head.
- AX-R11 passes: a PQ memo cannot be read with the classical key alone, an encryption failure never falls back to classical, and both P2P peers derive the same key.
- AX-R14 passes: a committee vote that clears the latch or disables the last PQ family is rejected.
- AX-R17 passes: the canary signature is reproduced from the published seed.
- AX-R21 passes: Argon2id floors and the entropy floor are enforced in core, JS and Python, with identical seeds for identical inputs.
- AX-R22 passes: family separation is asserted in code, and no consensus path is reachable with SHA-1.
- Every vector in `docs/fixtures/kdf/argon2id_vectors.json` is reproduced by C++, JS and Python.

## Phase 4: Clients and replay

The phase gate is AX-RJ, AX-RP, AX-R23, and AX-RD. The gate checklist is at the end of the phase.

### Task 4.1: bitshares-js client fidelity

**Files:**
- Modify: `repos/bitshares-js/lib/serializer/src/operations.js` (regenerate, do not hand edit)
- Modify: `repos/bitshares-js/lib/serializer/src/types.js`
- Modify: `repos/bitshares-js/lib/chain/TransactionBuilder.js`
- Create: `repos/bitshares-js/lib/pq/fees.js`
- Create: `repos/bitshares-js/lib/pq/governance.js`
- Create: `repos/bitshares-js/test/pq/*.js`

**Interfaces:**
- `Types.pq_public_key` and `Types.pq_signature` mirror the core codecs exactly.
- `serializeFeeSchedule(schedule)` reproduces the core `fee_parameters` order including tags 78 and 79.
- `buildProposalCreate({ ops, expiration, reviewPeriod })` serializes a PQ operation inside a proposal.
- `TransactionBuilder.addPqSignature(keyRef, sig)` appends the envelope.
- `getRequiredSignaturesPq(trx, authorities)` returns `{ classical, pq }`.
- `getPqStatus()` returns `{ class, activation, latch, deadline, schemes }`.
- The weight accumulator uses `Number` only up to 2^53 and `BigInt` above it.

**Why:** A JS client that serializes one byte differently from core builds a transaction the chain rejects, or worse, one the chain accepts with a different meaning. The client is where most users meet the wire format.

**Do not:** hand-edit `operations.js`. Regenerate it from `js_operation_serializer`. Do not parse a weight above 2^53 with `Number`.

- [ ] **Step 1: Write the failing tests**

`test/pq/fee-schedule.test.js` asserts byte-identical fee schedule encoding against the shared corpus. `governance.test.js` builds, signs, submits, approves, and executes a committee parameter change on a private chain. `envelope.test.js` asserts a wrong-length signature is rejected client-side. `weight.test.js` covers 65536 and 2^53+1. `status.test.js` renders the three new surfaces against fixture API responses.

- [ ] **Step 2: Run, then implement, then commit**

Run: `npm test -- --grep pq`
Expected: PASS.
```bash
git add lib test
git commit -m "feat(js): fee schedule, governance path and PQ envelope fidelity"
```

### Task 4.2: python-bitshares client fidelity

**Files:**
- Modify: `repos/python-bitshares/bitsharesbase/operations.py`
- Modify: `repos/python-bitshares/bitsharesbase/signedtransactions.py`
- Modify: `repos/python-bitshares/bitshares/transactionbuilder.py`
- Create: `repos/python-bitshares/bitsharesbase/pq/fees.py`
- Create: `repos/python-bitshares/bitsharesbase/pq/governance.py`
- Create: `repos/python-bitshares/tests/test_pq_fidelity.py`

**Interfaces:** same five surfaces as Task 4.1, in Python, with the same names where the language allows.

**Why:** Same reason as Task 4.1. Exchanges and custodians run Python. A client that lags core on encoding produces transactions the chain rejects.

**Do not:** copy the JS output and call it Python evidence. Generate from the Python encoder. Do not change an existing public method signature; add a PQ variant.

- [ ] **Step 1: Write the failing tests**

Byte-identical fee schedule and proposal encoding against the corpus. Authority satisfaction above 65535 with account and address authorities. Committee parameter change end to end. Wrong-length signature rejected client-side.

- [ ] **Step 2: Run, then implement, then commit**

Run: `python3 -m pytest tests/test_pq_fidelity.py -q`
Expected: PASS.
```bash
git add bitsharesbase tests
git commit -m "feat(py): fee schedule, governance path and PQ envelope fidelity"
```

### Task 4.3: Replay doctrine

**Files:**
- Create: `tooling/replay_mainnet_log.py`
- Create: `docs/evidence/replay-scope.md`
- Create: `.github/workflows/replay.yml`
- Modify: `tests/fixtures/wire/cases.json`

**Interfaces:**
- `replay_mainnet_log.py --log PATH --expect-head N` replays a real block log and asserts the head id, the recorded ids of the first and last block, the transaction count, and every operation tag seen.
- Coverage statement: `docs/evidence/replay-scope.md` names the block range, the node version, the build hash, and every operation not covered.

**Why:** Replay is the only test that reads real historical bytes. A 35,000-block log with a stated coverage limit is evidence. A claim that "the suite passes" is not.

**Do not:** filter out a block that fails. Report the block number and the offset. Do not change the expected head to match a wrong replay.

- [ ] **Step 1: Write the failing test**

Run the script against the existing 35,003-block log. Expected: FAIL under the current tree at the first block containing a public key, with the offset reported.

- [ ] **Step 2: Run after Phase 1, then commit**

Run: `python3 tooling/replay_mainnet_log.py --log <path> --expect-head <id>`
Expected: PASS.
```bash
git add tooling/replay_mainnet_log.py docs/evidence/replay-scope.md .github/workflows/replay.yml tests/fixtures/wire/cases.json
git commit -m "test(chain): replay a recorded mainnet log and state the coverage limits"
```

### Task 4.4: BSIP package

**Files:**
- Modify: `docs/BSIP-137-variant-types.md` through `docs/BSIP-144-legacy-sunset.md`
- Complete: `docs/BSIP-145-state-hash.md` and `docs/BSIP-149-canary.md`, which Tasks 3.3 and 3.5 created
- Create: `docs/BSIP-146` through `docs/BSIP-148`, `docs/BSIP-150` through `docs/BSIP-153`, following the titles in spec Section 11
- Create: `tooling/check_bsip_package.py`
- Create: `docs/bsip-index.json`

**Interfaces:**
- `bsip-index.json` maps each BSIP number to its title, owning package, acceptance gates, and status.
- `check_bsip_package.py --check` fails when an indexed BSIP file is missing, lacks a `## Merged position` section, or cites a gate id that does not exist in the spec's acceptance index.

**Why:** A BSIP that cites a gate nobody defined reads as approved when it is not. The index makes every proposal traceable to a test that decides it.

**Do not:** mark a BSIP final that has no acceptance gate. Do not delete an existing draft's content; add the merged position and record what changed.

- [ ] **Step 1: Write the failing check**

Run the script against the current `docs/`. Expected: FAIL, BSIPs 145 to 153 missing and 137 to 144 lack the section.

- [ ] **Step 2: Update and write the BSIPs**

Carry the merged positions from spec Section 11. Each BSIP states what changed against its previous draft, the wire vectors it adds, and the gate that proves it. Keep the existing eight drafts' structure.

- [ ] **Step 3: Run, then commit**

Run: `python3 tooling/check_bsip_package.py --check`
Expected: PASS for 137 through 153.
```bash
git add docs/BSIP-*.md docs/bsip-index.json tooling/check_bsip_package.py
git commit -m "docs: align the BSIP package with the merged repair positions"
```

### Phase 4 gate

- AX-RJ passes: JS reproduces every corpus case byte for byte, including fee schedules and proposals.
- AX-RP passes: Python reproduces every corpus case byte for byte.
- AX-R23 passes: the recorded log replays to the expected head with the stated coverage limits.
- AX-RD passes: `check_bsip_package.py --check` passes for 137 through 153.
- No client test asserts an encoding that the C++ corpus does not also contain.

## Phase 5: Fork 2 and Fork 3

These tasks do not start until Fork 1 is green. They are listed to fix scope and order, not to schedule work now.

- **Task 5.1, migration ladder (R15).** Add `pq_authority_deadline` and `pq_witness_deadline` as chain parameters. Refuse classical-only recipients at the transfer evaluator after activation plus six months. Deschedule witnesses without a PQ key at activation plus six months. Post-deadline recovery accepts no classical signature evidence. Tests: AX-R15.
- **Task 5.2, protected profile (R16).** Owner-change delay, recovery commitment with a contest freeze, guardian set, vault accounts, light profile. Gated on AX-R18. Tests: AX-R16.
- **Task 5.3, Fork 3 enforcement.** Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable, each on its own vote. Tests: the Fork 3 rows of the acceptance index.

## Appendix A: Defect traceability

| Defect | Task |
|---|---|
| D0 operation and fee-parameter tag shift | 1.5 |
| D1 `public_key_type` | 1.3 |
| D2 `signature_type` | 1.4 |
| D3 PQ key ordering, address, JSON, stale tag comment | 1.3, 2.3 |
| D4 PQ signature verification absent | 2.2, 2.3 |
| D5 PQ witness signing absent | 2.4 |
| D6 PQ memo path absent | 3.1 |
| D7 attacker-controlled allocation on decode | 1.1 |
| D8 `account_migrate_pq` drops address authorities | 2.6 |
| D9 test suite does not build | 0.1, 1.3 |
| D10 Argon2id single tier and OpenSSL throw | 3.7 |
| D11 variable-time ECDH | 0.2 |
| D12 classical-only P2P handshake and `hello_message` field order | 1.6, 3.2 |
| D13 missing anchor, canary, model, dual verifier, governance floor, security target | 0.4, 0.5, 0.7, 2.1, 3.3, 3.4, 3.5 |

## Appendix B: Branch and commit rules

- Branch per task or per small task group, named `pqr<N>-<slug>` with the repo prefix: `core/`, `fc/`, `js/`, `py/`.
- Conventional commit messages. One logical change per commit.
- Every task ends with its named test command green in the commit message body.
- The fc work merges to `bitshares/bitshares-fc` first. The core submodule pin moves only to a published commit.
- Auditors return JSON only. The dispatcher commits.
- Record `git rev-parse HEAD` before and after every audit round.

## Appendix C: Verification commands

```bash
# Core build and tests
cd repos/bitshares-core/_build && make -j"$(nproc)" chain_test witness_node
./tests/chain_test --run_test=pq_* --run_test=wire_* --run_test=activation_*
python3 ../../../tooling/check_operation_tags.py --check
python3 ../../../tooling/check_api_arity.py --check

# fc
cd repos/bitshares-core/_build && ./libraries/fc/tests/all_tests --run_test=pq_* --run_test=ecdh_*

# JS
cd repos/bitshares-js && npm test

# Python
cd repos/python-bitshares && python3 -m pytest tests -q

# Cross-repo
python3 tooling/check_wire_fixtures.py --check
python3 tooling/check_citations.py --check docs/
python3 tooling/check_submodule_pins.py
```

## Appendix D: Open decisions before Phase 2

1. Which second verifier ships for ML-KEM-1024 on the pinned toolchain. Task 2.1 blocks on the answer and records the pairing in the CBOM.
2. Whether the activation floor stays at the current `2030-01-01` constant or moves earlier for devnet. Task 1.10 reads it from one place and documents the override.
3. Whether SLH-DSA ships in Fork 1 at all. Default is no, per the reject list. Task 1.3 keeps the tag reserved either way.
4. The exact block range for AX-R23. Task 4.3 needs a log with at least one witness operation, one memo, one authority update, and one operation above tag 42.

## Appendix E: Phase summary

| Phase | Tasks | Gate |
|---|---|---|
| 0 | 0.1 to 0.7 | Build restored, ECDH shipped, pin check live, citation ledger live, security target published |
| 1 | 1.1 to 1.10 | AX-R3, AX-R4, AX-R5 |
| 2 | 2.1 to 2.7 | AX-R7, AX-R8, AX-R9, AX-R12, AX-R13 |
| 3 | 3.1 to 3.7 | AX-R10, AX-R11, AX-R14, AX-R17, AX-R21, AX-R22 |
| 4 | 4.1 to 4.4 | AX-RJ, AX-RP, AX-R23, AX-RD |
| 5 | 5.1 to 5.3 | Fork 1 already green; each Fork 2 and 3 item on its own vote |




## Appendix F: Troubleshooting by symptom

Find the symptom, read the cause, apply the fix. If the fix is not on this list, stop and write a FIXME instead of improvising in a consensus file.

| Symptom | Likely cause | Fix |
|---|---|---|
| A legacy byte test fails by exactly one byte at the front | A PQ tag byte is being written in legacy format | Confirm the field is `pq_gated` and the test runs under `scoped_pq_format(pq_format::legacy)` |
| A legacy byte test fails by one or two bytes before the end | A varint length is written for a fixed-size type | Remove `FC_REFLECT` from the PQ type and use the exact-size codec from Task 1.1 |
| `unpack` throws `unsupported_pq_algorithm` | A reserved tag was reached | Check the tag byte. Tag 1 is ML-DSA-65 and must be rejected; do not add a backend |
| `fc::raw::pack` not found for `pq_gated<T>` | The overload is declared inside the closing braces of `fc::raw` | Move the include of `pq_format.hpp` to the end of `raw.hpp` |
| `chain_test` fails to link on `boost::optional` | Two `optional` types are visible | Use `fc::optional` in the file that fails; do not add a `using` at namespace scope |
| `operation_printer.cpp` fails on a public key conversion | The variant `public_key_type` is still in the tree | Finish Task 1.3; do not patch the printer |
| Block replay diverges at the first block with a memo | `memo_data` gained an ungated field | Task 1.6; the field must be last and gated |
| Fee quote differs from the charged fee | The quote used the legacy size | Task 2.7; compute the size under the next block's format |
| Authority check passes with no PQ signature | `pq_key_auths` is not consulted | Task 2.3; the checker must call the store for each PQ key |
| Two peers connect then drop after `hello` | `hello_message` field order changed | Task 1.6; restore the upstream order and move PQ data into `user_data` |
| A test passes when run alone and fails in the suite | Shared thread-local format leaked | Wrap each test in `scoped_pq_format`; do not reset a global by hand |
| ASan reports a large allocation on decode | A length prefix drives a `resize` | Task 1.1; fixed sizes only, no length from the wire |
| TLC reports a different state count from Python | The two models disagree on a transition | Fix the model, not the expected count. Report both numbers in the commit body |

## Appendix G: Test skeleton and evidence block

Every Boost test in this plan follows the same shape. Copy it and replace the three commented lines.

```cpp
BOOST_AUTO_TEST_CASE( example_case_name )
{
   // 1. Arrange: the smallest fixture that reproduces the condition.
   database_fixture fix;

   // 2. Act: one call, the one the case is named for.
   auto result = fix.db.some_call();

   // 3. Assert: one property, stated so a failure names the cause.
   BOOST_CHECK_EQUAL( result, expected_value );
}
```

Rules for the three parts:

- Arrange builds no more state than the assertion needs. A test that needs the whole genesis set is a different test.
- Act is one call. If the case needs two calls to set up, the setup goes in Arrange.
- Assert states one property. Two unrelated checks in one case mean two cases.

Every task commit message body carries this block, filled in:

```
Task: <task id>
Command: <the exact command run>
Exit: <0>
Cases: <number of test cases run, from the output>
Output (last 3 lines):
<the last three lines, pasted verbatim>
```

A commit whose body says "tests pass" without this block is rejected at review, even when the code is correct.
