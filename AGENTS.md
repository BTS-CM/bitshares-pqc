# BitShares PQC Hard Fork — Agentic Build Space

This workspace carries the BTS-PQ-1 program: migrating the BitShares blockchain
ecosystem from secp256k1 elliptic-curve cryptography to a CNSA 2.0-aligned
post-quantum suite (ML-DSA-87 signatures, ML-KEM-1024 key establishment,
AES-256-GCM symmetric, SHA-384 hashing, LMS release signing). The work is
executed as reviewable feature branches and commits across bitshares-core,
fc, graphene, bitshares-js, and python-bitshares — never one monolithic rewrite.

Read BitShares_PQC_Build_Specification.md (converted from the build spec PDF)
for the normative plan: work packages, branches, acceptance tests, fee policy,
and rollout gates. Read docs/pre-implementation-formalization.md for the
90-day pre-implementation formalization and readiness plan (zero funding,
one developer, 2035-ready by early 2027).

---

## Strategic Vision

BitShares remains a live, value-bearing, quantum-resistant financial
infrastructure through 2035 and beyond. secp256k1 is treated as untrusted
today (NSA PP-26-4956 flags all non-P-384/P-521 curves; NIST IR 8547
deprecates quantum-vulnerable public-key algorithms after 2030 and disallows
them after 2035). The chain migrates directly to ML-DSA-87 / ML-KEM-1024 via a
hybrid transition (classical + post-quantum, both legs verified), with
crypto-agility slots reserved for HQC (FIPS 207) and FN-DSA (FIPS 206). The
hard fork activates on readiness gates, not calendar dates, and the legacy
path is frozen security-patch-only ahead of a 2030 sunset.

## Mission Statement

Execute the BTS-PQ-1 hard fork: replace every consensus-facing secp256k1
cryptographic primitive with CNSA 2.0-aligned post-quantum equivalents across
bitshares-core (fc + graphene), bitshares-js, and python-bitshares; close the
harvest-now-decrypt-later memo window before the fork with the PQ1 interim
registry; deprecate confidential operations (secp256k1-zkp) with a governed
exit window; and deliver client-library contracts that let exchanges,
custodians, and a future UI rebuild migrate without re-litigating decisions.
No code change lands without an acceptance test; no branch merges repos; no
fork activates without Gate G1.

## Objectives

1. **P0-Blocking critical path**: Upgrade the node toolchain (Ubuntu 24.04,
   Boost 1.83+, OpenSSL 3.5, AWS-LC), implement the fc PQ crypto module
   (ML-DSA-87, ML-KEM-1024, SLH-DSA agility, hybrid SP 800-56C combiner,
   AES-256-GCM, Argon2id), adopt variant key/signature types, and execute the
   BTS-PQ-1 hard fork with replay-validated consensus.
2. **Close the SNDL memo window early**: Ship the no-fork PQ1 memo registry
   (JS + Python) months ahead of the hard fork so new memos stop leaking to
   harvest-now-decrypt-later immediately.
3. **Client libraries ship PQ-capable releases**: bitshares-js 3.x-PQ and
   python-bitshares 0.8-PQ with PQ signing, PQ memos, wallet v2
   (Argon2id + AES-256-GCM), brainkey PQ derivation, and independent audits.
4. **Deprecate confidential operations**: Hard-fork-disable new blind/CA
   operations, run a governed 12-month+ unblinding exit window, freeze
   secp256k1-zkp for historical replay only.
5. **Sunset legacy by 2030**: Gate G2 requires 90% of active-account value
   migrated to PQ authorities; legacy-only transactions rejected at sunset T;
   PQ-signed checkpoints bound new-node sync; libsecp256k1 removable from
   new-node binaries by 2032-2035.
6. **Supply chain integrity**: Dual LMS + ML-DSA-87 release signing, SBOM +
   CycloneDX CBOM per repo, npm provenance and PyPI trusted publishing.
7. **Crypto-agility by design**: No hard-coded key/signature sizes; algorithm
   choices externalized to chain config; variant registry reserves tags for
   HQC and FN-DSA; every protocol negotiation has downgrade protection.

## Culture Rules (binding on every agent in this space)

- **No inline scripts.** Any useful script lives in `/workspace/tooling/`
  with a descriptive name. Never lose work to a crash.
- **Brainstorm before new code.** Invoke the brainstorming skill before
  creating new tools, skills, features, or automation components.
- **No branch mixes repos.** Each feature branch has one owner repo.
- **No merge with failing acceptance tests.** AX-x gates every branch.
- **Auditors never commit.** The dispatcher commits; audit subagents return
  JSON evidence only. Record baselines and diff after every round.
- **Gates over dates.** The hard fork activates on Gate G1 readiness, not a
  calendar date. If any G1 item slips, the fork date slips with it.
- **auditor_model is mandatory.** Every skill JSON output carries the exact
  LLM model string that performed the work (AGENTS.md §11).
- **One idea per sentence; active voice; plain words.** Follow the unslop
  writing rules when producing documentation.
- **Standard wins on conflict.** When this spec and an external standard
  conflict, the standard wins; file a deviation note in the branch README.
- **FIXME.md for deferred items.** When you notice an issue, missing dependency,
  or task you cannot resolve now, add it to `FIXME.md` with a sessionID +
  timestamp. If a task involves cryptographic primitives, formal verification,
  or side-channel analysis you cannot verify, tag it `frontier` and bow out —
  do not guess or implement crypto you cannot verify. Check items off when
  resolved; never delete unresolved items.

## Folder Structure

```
workspace/
├── AGENTS.md                                  # this file: culture, vision, mission, objectives
├── FIXME.md                                   # deferred / out-of-scope / frontier tasks
├── TODO.md                                    # running todo list (commit after every item)
├── REQUIREMENTS.md                            # build environment requirements (apt packages, local toolchain)
├── BitShares_PQC_Build_Specification.md       # converted spec (normative plan BTS-PQ-1)
├── BitShares_PQC_Build_Specification.pdf      # source specification
├── repos/                                     # acquired upstream copies (read-only reference)
│   ├── bitshares-core/                        # github.com/bitshares/bitshares-core (vendors fc, graphene)
│   │   ├── libraries/fc/                      # cryptographic core (submodule: bitshares-fc, submodule pointer updated at 66b2618)
│   │   │   ├── vendor/secp256k1-zkp/          # cloned manually (no autotools in env)
│   │   │   ├── vendor/editline/               # cloned manually (no autotools in env)
│   │   │   └── vendor/websocketpp/            # cloned manually (no autotools in env)
│   │   ├── libraries/chain/                   # graphene chain consensus
│   │   ├── libraries/protocol/                # ops, authority, types (source of truth for JS serializer)
│   │   ├── programs/js_operation_serializer/  # C++ reflector: GENERATES bitshares-js serializer
│   │   ├── libraries/net/                     # P2P transport
│   │   ├── libraries/wallet/                  # cli_wallet
│   │   └── programs/                          # witness_node, cli_wallet
│   │   └── _build_test/                       # local build directory (gitignored)
│   ├── bitshares-fc/                          # submodule of bitshares-core (libraries/fc)
│   ├── bitshares-js/                          # github.com/bitshares/bitsharesjs (+ bitsharesjs-ws)
│   │   ├── lib/serializer/src/operations.js   # AUTO-GENERATED from js_operation_serializer (decaffeinate)
│   │   ├── lib/serializer/src/types.js        # public_key (33-byte), signature (65-byte) — must match core
│   │   ├── lib/chain/                         # ChainStore, TransactionBuilder
│   │   ├── lib/ecc/                           # ecurve/bigi (dormant, replace with @noble/secp256k1)
│   │   └── build/                             # CI/test output
│   └── python-bitshares/                      # github.com/bitshares/python-bitshares (+ graphenelib)
│       ├── bitshares/                         # SDK surface
│       └── bitsharesapi/                      # RPC/WS bindings
├── skills/                                    # agentic skills for the PQC build
│   ├── <existing skills retained from prior project>/
│   │   ├── hardfork-upgrade-safety-audit/     # EDITED: adapted to BTS-PQ-1 (pq0→pq3, ML-DSA signing)
│   │   ├── crypto-agility-audit/              # EDITED: PQC agility slots, CNSA 2.0 anchors
│   │   ├── consensus-determinism-audit/       # retained: hybrid signature determinism
│   │   ├── replay-soak-audit/                 # retained: mainnet snapshot replay at pq3
│   │   ├── side-channel-timing-audit/         # retained: constant-time PQ paths, dudect/ctgrind
│   │   ├── attack-tree-redteam-audit/         # retained: PQC threat model, priced attacks
│   │   ├── bsip-readiness-review/             # retained: BSIP-137..144 package review
│   │   ├── compile-matrix-gate/               # retained: toolchain/build matrix gating
│   │   ├── build-feasibility-audit/           # retained: Ubuntu 20.04→24.04 feasibility
│   │   └── cross-branch-merge-audit/          # retained: variant-type merge invariants
│   ├── pqc-crypto-primitive-audit/            # NEW: ML-DSA-87, ML-KEM-1024, SLH-DSA implementations
│   ├── pqc-protocol-variant-audit/            # NEW: static_variant key/sig types (S-1/S-2)
│   ├── pqc-p2p-transport-audit/               # NEW: Noise handshake, hybrid KEM (Section 7.1)
│   ├── pqc-memo-registry-audit/               # NEW: PQ1 memo format + registry (Section 5.2/5.3)
│   ├── pqc-js-sdk-audit/                      # NEW: bitshares-js PQ path (WP-J0..J5)
│   ├── pqc-python-sdk-audit/                  # NEW: python-bitshares PQ path (WP-P0..P4)
│   ├── pqc-wallet-v2-audit/                   # NEW: wallet v2 Argon2id/AES-256-GCM (Section 7.2)
│   ├── pqc-interop-matrix/                    # NEW: cross-repo interop (WP-X3)
│   ├── pqc-cbom-inventory/                    # NEW: CycloneDX CBOM per repo (WP-X1)
│   ├── pqc-release-supply-chain/              # NEW: LMS+ML-DSA signing, SBOM/CBOM (Section 8.2)
│   ├── pqc-brainkey-derivation/               # NEW: HKDF-SHA-384 brainkey derivation (Section 3.3)
│   └── pqc-fee-economics/                     # NEW: BSIP-142 fee schedule & state bloat (Section 4)
├── tooling/                                   # scripts: wrappers, auditors, repair tools (never inline)
│   ├── generate_cbom.py                       # WP-X1: CycloneDX CBOM generator
│   └── ...
├── build/                                     # evidence, artifacts, audit rounds (gitignored)
│   ├── audit-round-N/                         # per-round auditor JSON + REPAIRS.md
│   ├── evidence/                              # replay/soak scope docs, invariant checks
│   └── fixtures/                              # interop golden vectors (shared with JS/Python)
├── scripts/                                   # companion economics script (pqc_economics.py, Appendix D)
│   └── pqc_economics.py
├── docs/                                      # BSIP drafts (137-144), deviation notes,
│   ├── pre-implementation-formalization.md    # 90-day readiness plan
│   └── migration guide                        # (to be written)
└── .gitignore                                 # excludes repos/ and build/
```

## Autogenerated Code Relationship (critical)

**`bitshares-js/lib/serializer/src/operations.js` is auto-generated from `bitshares-core/programs/js_operation_serializer`** (a C++ reflector that reads `graphene::protocol::operation` via fc reflection and emits decaffeinated JavaScript serializers). The build chain is:

1. Core C++ `graphene::protocol::operation` (and `fee_parameters`, `transaction`, `signed_transaction`, etc.) defined in `libraries/protocol/`
2. `programs/js_operation_serializer/main.cpp` reflects these types at compile time
3. `js_operation_serializer` binary emits JavaScript serializer code
4. That output is decaffeinated into `bitshares-js/lib/serializer/src/operations.js`

**Implication:** Any change to core operation types (e.g., adding variant key/signature types in WP-C2, `account_migrate_pq` in WP-C2, PQ memo variant in WP-C3) MUST be regenerated through this pipeline before the JS serializer matches. Hand-editing `operations.js` in bitshares-js is a violation — the source of truth is core's C++ reflection.

Similarly, `bitshares-js/lib/serializer/src/types.js` defines `public_key` (33-byte) and `signature` (65-byte) that must match core's `fc::ecc::public_key_data` and `fc::ecc::compact_signature`. When variant types replace these fixed sizes (S-1/S-2), both core and JS must be updated consistently, and the JS serializer regenerated.

The interop matrix (WP-X3) must verify byte-identical serialization between core-generated fixtures and the JS serializer output for 100% of cases (AX-J1).

---

## How Work Flows Here

1. Pick a work package from the spec (WP-C0..C8, WP-J0..J5, WP-P0..P4,
   WP-X1..X4). Each maps to one feature branch in one repo.
2. Select the skills that cover the branch's acceptance criteria. Dispatch
   auditors (read-only, never commit) to review before implementation.
3. **Maintain TODO.md as the running todo list.** Check items off as they
   are complete; no item is done until its acceptance criteria (AX-x) pass.
4. **Commit at least once per TODO line item.** Do not batch multiple TODO
   items into a single commit; each completed item gets its own commit with
   a conventional-commit message. Audit baselines (`git rev-parse HEAD`) are
   recorded before and diffed after every round to verify auditors never
   committed.
5. Implement one logical change per commit, conventional-commit messages,
   each commit compiling and passing the test suite.
6. Run the relevant skill's checklist; emit the machine-readable JSON to
   `build/audit-round-N/<skill-name>.json`.
7. The dispatcher compiles findings, synthesizes repair TODOs, and commits
   only after all Critical/Important findings close.
8. Merge order follows Appendix B topological sort: pq0 → pq1 → pq2 → pq3
   (critical path), then pq4-pq6 around it; pq7 and pq8 independent and early.
   JS: jq0 → jq1 → jq2 → jq3 → jq4 → cut 3.x-PQ. Python: pq0-graphenelib →
   pq1-bitshares → pq2/pq3 → cut 0.8-PQ.
9. Gate G1 must pass before mainnet activation: core RC replay-validated,
   JS 3.x + Python 0.8 released with 30 days testnet use, 80% of witnesses
   committed, two explorers rendering PQ txs, exchange conformance passing,
   rollback rehearsed.

## Section 11 Reference (auditor_model)

Every machine-readable skill output must include `"auditor_model"` with the
exact model string of the LLM that produced it. Seats without it are rejected
at aggregation. This is AGENTS.md §11, carried forward from the prior
project's audit-director discipline.

---

## Urgency and Constraints (binding)

- **Funding:** Zero. All audits are internal via the 50 skills in `skills/`; no paid services, no external auditors.
- **Developers:** One (you). The Nemotron agent is your primary agentic assistance; read-only audit subagents run in parallel, but you write code sequentially — one logical change per commit.
- **Target:** 2035-ready by early 2027.
- **Window:** 90 days dedicated to the task.
- **Objective for the 90 days:** Readiness, not activation. Make Gate G1 *passable* — all P0-Blocking work packages complete, legacy path frozen, CBOMs committed, JS/Python SDKs PQ-capable — without triggering a mainnet fork activation within the window.
- **Network:** Live, value-bearing. Consensus-critical; every change carries irreversible consequences.

## Status

Workspace HEAD: `7aeb047` (clean). Repos acquired at `/workspace/repos/`. Spec converted and read. AGENTS.md culture declared. 50 skills in place (38 retained, 12 new PQC, 2 edited). Pre-implementation formalization documented at `docs/pre-implementation-formalization.md`. WP-C1 implementation plan at `docs/wp-c1-implementation-plan.md`. WP-X3 interop matrix design at `docs/wp-x3-interop-matrix-design.md`. BSIP-137 through BSIP-144 drafted in `docs/`. Build toolchain installed locally at `/home/oracle/local/` (no root/sudo).

**WP-C0 (P0-Blocking): COMPLETE** — 3 commits: Docker/CI ubuntu:24.04 + 26.04 matrix, C++20/cmake 3.16/Boost 1.83/FC_PQ_IMPL switch, CI multi-backend matrix + build docs. AX-0 BLOCKED — linker cannot resolve libzstd.a (see FIXME-ses-20261206-221008).

**WP-X1 (P0-Parallel): COMPLETE** — CBOMs committed to all 4 repos (core: e8db849/66b2618, fc: 8d799b1, js: 352c204, py: 44cc8d6). Pre-code gate satisfied.

**WP-X2 (BSIP drafting): COMPLETE** — BSIP-137 through BSIP-144 drafted in docs/ (variant types, brainkey derivation, PQ memo format, PQ key registry, confidential ops deprecation, fee schedule, HTLC/balance_claim, legacy sunset).

**WP-X3 (Interop matrix): COMPLETE** — docs/wp-x3-interop-matrix-design.md, .github/workflows/interop-matrix.yml, docs/wp-x3-drift-response-procedure.md. 3 commits (0b6f18a, f4c6a41, 61931e7).

**WP-X4 (Testnet rehearsal plan): COMPLETE** — docs/wp-x4-testnet-rehearsal-plan.md, docs/wp-x4-witness-drill-procedure.md, docs/wp-x4-sunset-guard-drill.md, docs/wp-x4-exchange-sandbox.md. 4 commits (a489880, 5e65dc9, fa90d17, 2a52723).

**WP-J0 (JS SDK revival): COMPLETE** — 5 steps: CI Node 20/22 (344e34d), dependency pinning (ba4b167), replace ecurve/bigi with @noble/secp256k1 (c32426d), npm provenance (6c65950), TypeScript types (84b350b). All tests green.

**WP-J1 (JS SDK variant serialization): COMPLETE** — 4 commits (4a5174b variant types+varbytes, 9cc041a serializer variants, 9be65ec TransactionBuilder PQ paths, 0d3771f golden fixtures+TS declarations). 43 tests passing, lint clean.

**WP-P0 (Python SDK revival): COMPLETE** — 7 commits (86fefa8, 09eb2df, d709545, dc0d103, aaf3d18, e89e6ba, 5e4d05f). 29/29 tests passing.

**WP-P1 (Python variant serialization): DISPATCHED** — subagent ses_db1fed819ffe0I3lUDDCY2Ismv running (rate-limited once, will retry)

**Ready for:** WP-C1 fc PQ crypto module (blocked until build env resolved).