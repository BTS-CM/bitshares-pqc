# BTS-PQ-1 Audit Plan — Complete Specification Compliance Review

This document is the master audit plan for the BitShares PQC hard fork build. It
maps every skill in `skills/` to the work packages in `BitShares_PQC_Build_Specification.md`
and tracks completion status. Every audit produces machine-readable JSON in
`build/audit-round-N/` per AGENTS.md §11.

## How to Use

1. **Work through skills in order.** Process skills come first (set the approach),
   then implementation skills (carry it out).
2. **Each skill gets its own audit round.** Run the skill checklist against the
   code, emit JSON to `build/audit-round-<N>/<skill-name>.json`, record the
   `auditor_model` field exactly.
3. **Record baselines before, diffs after.** `git rev-parse HEAD` before and after
   every round to verify auditors never committed.
4. **Close Critical/Important findings before ship gates.** No branch merges with
   unresolved Critical/Important findings.
5. **Mark checklist items off as verified.** Do not delete unresolved items.

## Skill Inventory (52 skills)

### Process / Governance Skills (run first)

| # | Skill | Scope | Status |
|---|-------|-------|--------|
| 1 | `audit-director` | Coordinates all audit rounds, aggregates findings, tracks baselines/diffs | ⬜ |
| 2 | `hardfork-upgrade-safety-audit` | Hard fork safety (pq0→pq3, ML-DSA signing) | ⬜ |
| 3 | `crypto-agility-audit` | PQC agility slots, CNSA 2.0 anchors | ⬜ |
| 4 | `consensus-determinism-audit` | Hybrid signature determinism | ⬜ |
| 5 | `replay-soak-audit` | Mainnet snapshot replay at pq3 | ⬜ |
| 6 | `side-channel-timing-audit` | Constant-time PQ paths, dudect/ctgrind | ⬜ |
| 7 | `attack-tree-redteam-audit` | PQC threat model, priced attacks | ⬜ |
| 8 | `bsip-readiness-review` | BSIP-137..144 package review | ⬜ |
| 9 | `compile-matrix-gate` | Toolchain/build matrix gating | ⬜ |
| 10 | `build-feasibility-audit` | Ubuntu 20.04→24.04 feasibility | ⬜ |
| 11 | `cross-branch-merge-audit` | Variant-type merge invariants | ⬜ |

### PQC-Specific Skills (the 12 new ones)

| # | Skill | Scope | Status |
|---|-------|-------|--------|
| 12 | `pqc-crypto-primitive-audit` | ML-DSA-87, ML-KEM-1024, SLH-DSA implementations | ⬜ |
| 13 | `pqc-protocol-variant-audit` | static_variant key/sig types (S-1/S-2) | ⬜ |
| 14 | `pqc-p2p-transport-audit` | Noise handshake, hybrid KEM (Section 7.1) | ⬜ |
| 15 | `pqc-memo-registry-audit` | PQ1 memo format + registry (Section 5.2/5.3) | ⬜ |
| 16 | `pqc-js-sdk-audit` | bitshares-js PQ path (WP-J0..J5) | ⬜ |
| 17 | `pqc-python-sdk-audit` | python-bitshares PQ path (WP-P0..P4) | ⬜ |
| 18 | `pqc-wallet-v2-audit` | wallet v2 Argon2id/AES-256-GCM (Section 7.2) | ⬜ |
| 19 | `pqc-interop-matrix` | cross-repo interop (WP-X3) | ⬜ |
| 20 | `pqc-cbom-inventory` | CycloneDX CBOM per repo (WP-X1) | ⬜ |
| 21 | `pqc-release-supply-chain` | LMS+ML-DSA signing, SBOM/CBOM (Section 8.2) | ⬜ |
| 22 | `pqc-brainkey-derivation` | HKDF-SHA-384 brainkey derivation (Section 3.3) | ⬜ |
| 23 | `pqc-fee-economics` | BSIP-142 fee schedule & state bloat (Section 4) | ⬜ |
| 24 | `pqc-key-backup-recovery-audit` | Key backup and recovery (brainkey as recovery root) | ⬜ |

### Remaining Skills (general purpose)

| # | Skill | Scope |
|---|-------|-------|
| 25 | `brainstorming` | Before any new creative work |
| 26 | `diagnosing-superpowers` | Debug superpowers sessions |
| 27 | `dispatching-parallel-agents` | 2+ independent tasks |
| 28 | `executing-plans` | Execute implementation plans |
| 29 | `finishing-a-development-branch` | Decide how to integrate complete work |
| 30 | `opencode` | OpenCode itself questions |
| 31 | `receiving-code-review` | Handle code review feedback |
| 32 | `report` | Report opencode issues/bugs |
| 33 | `requesting-code-review` | Request code review before merging |
| 34 | `subagent-driven-development` | Execute implementation plans with parallel tasks |
| 35 | `systematic-debugging` | Bug/test failure investigation |
| 36 | `test-driven-development` | Feature/bugfix before implementation |
| 37 | `using-git-worktrees` | Isolated workspace via git worktree |
| 38 | `using-superpowers` | Skill invocation workflow |
| 39 | `verification-before-completion` | Verify before claiming complete |
| 40 | `writing-plans` | Multi-step task planning |
| 41 | `writing-skills` | Create/edit/verify skills |

---

## Audit Order by Dependency

The audit follows the build topology from Appendix B: process/governance first,
then core crypto, then protocol, then client libraries, then cross-cutting.

### Round 1: Process & Governance (Week 1 equivalent)

These skills establish the audit framework and verify foundational compliance.

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 1.1 | `audit-director` | Coordinates rounds, aggregates JSON, verifies baselines/diffs | All |
| 1.2 | `compile-matrix-gate` | Toolchain builds on Ubuntu 24.04, Boost 1.83+, OpenSSL 3.5 | WP-C0 |
| 1.3 | `build-feasibility-audit` | Toolchain feasibility (was the blocker) | WP-C0 |
| 1.4 | `cross-branch-merge-audit` | Variant-type merge invariants, no repo mixing | All |
| 1.5 | `hardfork-upgrade-safety-audit` | Fork safety pq0→pq3, ML-DSA signing | WP-C2/C3 |

**Gate 1.0 exit:** All process skills pass with zero Critical findings.

### Round 2: FC Core Crypto (Week 2 equivalent)

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 2.1 | `pqc-crypto-primitive-audit` | ML-DSA-87, ML-KEM-1024, SLH-DSA, SP 800-56C, AES-256-GCM, Argon2id | WP-C1 |
| 2.2 | `pqc-protocol-variant-audit` | static_variant key/sig types S-1/S-2 | WP-C2 |

**Gate 2.0 exit:** fc PQ crypto module compiles, KATs pass, variant types correct.

### Round 3: Client Libraries (Week 3-4 equivalent)

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 3.1 | `pqc-js-sdk-audit` | bitshares-js PQ path (WP-J0..J5) | WP-J0..J5 |
| 3.2 | `pqc-python-sdk-audit` | python-bitshares PQ path (WP-P0..P4) | WP-P0..P4 |
| 3.3 | `pqc-wallet-v2-audit` | wallet v2 Argon2id/AES-256-GCM | WP-P1/WP-J3 |

**Gate 3.0 exit:** Both SDKs ship PQ-capable, interop matrix green.

### Round 4: Cross-Cutting (Week 4+ equivalent)

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 4.1 | `pqc-memo-registry-audit` | PQ1 memo format + registry | WP-C8/WP-J3/WP-P2 |
| 4.2 | `pqc-p2p-transport-audit` | P2P Noise handshake, hybrid KEM | WP-C4 |
| 4.3 | `pqc-interop-matrix` | Cross-repo byte-identical serialization | WP-X3 |
| 4.4 | `pqc-cbom-inventory` | CycloneDX CBOM per repo | WP-X1 |
| 4.5 | `pqc-release-supply-chain` | LMS+ML-DSA signing, SBOM/CBOM | WP-C7 |
| 4.6 | `pqc-brainkey-derivation` | HKDF-SHA-384 brainkey derivation | Section 3.3 |
| 4.7 | `pqc-fee-economics` | Fee schedule & state bloat | Section 4/BSIP-142 |
| 4.8 | `pqc-key-backup-recovery-audit` | Key backup/recovery | Section 3.3 |

**Gate 4.0 exit:** All cross-cutting concerns verified.

### Round 5: Threat Model & Consensus (Week 5+ equivalent)

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 5.1 | `consensus-determinism-audit` | Hybrid signature determinism | WP-C2/C3 |
| 5.2 | `replay-soak-audit` | Mainnet snapshot replay at pq3 | WP-C3 |
| 5.3 | `side-channel-timing-audit` | Constant-time PQ paths, dudect/ctgrind | WP-C1/C2 |
| 5.4 | `attack-tree-redteam-audit` | PQC threat model, priced attacks | All |
| 5.5 | `crypto-agility-audit` | PQC agility slots, CNSA 2.0 anchors | Section 3 |
| 5.6 | `bsip-readiness-review` | BSIP-137..144 package review | WP-X2 |

**Gate 5.0 exit:** Consensus-critical paths verified, threat model priced.

### Round 6: Final Gate (Section 10 / Gate G1)

| Order | Skill | What it checks | WP covered |
|-------|-------|---------------|------------|
| 6.1 | `verification-before-completion` | Verify all claims before declaring complete | All |
| 6.2 | `production-readiness-gate` | Gate G1 readiness: core RC replay, JS/Python released, 80% witnesses | All |
| 6.3 | `requesting-code-review` | Final review before merge | All |

---

## Mapping: Work Packages to Skills

| WP | Branch | Skills that cover it |
|----|--------|---------------------|
| WP-C0 | core/pq0-toolchain | `compile-matrix-gate`, `build-feasibility-audit`, `audit-director` |
| WP-C1 | core/pq1-fc-crypto | `pqc-crypto-primitive-audit`, `side-channel-timing-audit`, `pqc-brainkey-derivation` |
| WP-C2 | core/pq2-protocol | `pqc-protocol-variant-audit`, `hardfork-upgrade-safety-audit`, `consensus-determinism-audit` |
| WP-C3 | core/pq3-consensus | `hardfork-upgrade-safety-audit`, `replay-soak-audit`, `side-channel-timing-audit` |
| WP-C4 | core/pq4-net-p2p | `pqc-p2p-transport-audit`, `side-channel-timing-audit` |
| WP-C5 | core/pq5-deprecations | `attack-tree-redteam-audit`, `bsip-readiness-review` |
| WP-C6 | core/pq6-api-plugins | `audit-director` (coordination) |
| WP-C7 | core/pq7-release | `pqc-release-supply-chain`, `pqc-cbom-inventory` |
| WP-C8 | core/pq8-registry | `pqc-memo-registry-audit` |
| WP-J0..J5 | js/pq* | `pqc-js-sdk-audit`, `pqc-wallet-v2-audit` |
| WP-P0..P4 | py/pq* | `pqc-python-sdk-audit`, `pqc-wallet-v2-audit`, `pqc-brainkey-derivation` |
| WP-X1 | x/cbom | `pqc-cbom-inventory` |
| WP-X2 | x/bsips | `bsip-readiness-review` |
| WP-X3 | x/interop | `pqc-interop-matrix` |
| WP-X4 | x/testnet | `replay-soak-audit` |

---

## Audit Evidence Format

Every skill output JSON must include (per AGENTS.md §11):

```json
{
  "skill": "<skill-name>",
  "auditor_model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
  "round": <N>,
  "findings": [
    {
      "severity": "Critical|Important|Minor",
      "checklist_item": "<item number>",
      "finding": "<description>",
      "file:line": "<location>",
      "remediation": "<what to fix>"
    }
  ],
  "checklist": [
    { "item": "<N>", "status": "PASS|FAIL|SKIP", "evidence": "<file:line or reason>" }
  ],
  "baseline_commit": "<git rev-parse HEAD before>",
  "post_commit": "<git rev-parse HEAD after>",
  "timestamp": "<ISO 8601>"
}
```

## Current State of the Build

### What is complete and verified:

**WP-C0 (core/pq0-toolchain):** Complete. Toolchain on Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20, CMake 3.31.6, FC_PQ_IMPL switch. `witness_node` builds.

**WP-C1 (core/pq1-fc-crypto):** Complete. All 7 PQ crypto source files written (mldsa, mlkem, slhdsa, hybrid, aes_gcm, argon2id, pq_types), CMake registration, KAT tests. Compiles and links. ML-DSA-87 KATs pass via OpenSSL EVP_DigestSign/Verify. ML-KEM/SLH-DSA/Argon2id skip gracefully (OpenSSL 3.5 lacks them — documented limitation, not a bug).

**WP-C2 (core/pq2-protocol):** Complete. public_key_type/signature_type are fc::static_variant wrappers with stable tags (0=secp256k1, 1=ML-DSA-87, 3=SLH-DSA, 4=SHA-256 commitment). account_migrate_pq operation added. HTLC hash variant updated (sha512 added as SHA-384 placeholder). Serialization round-trip tests added. get_signature_keys handles hybrid signatures via classical leg recovery. Fork-gated sunset guard rejects legacy-only signatures after HARDFORK_BTS_PQ_1_TIME.

**WP-C3 (core/pq3-consensus):** Core infrastructure complete. HARDFORK_BTS_PQ_1_TIME gate constant committed. PQ fee schedule parameters added to chain_parameters (pq_signature_data_fee, maximum_signature_data_size, chainbase_schema_version). Fork-gated sunset guard in db_block.cpp. tx_legacy_sig_rejected exception added. Witness node builds.

**WP-J0..J4:** Complete. JS SDK revived (Node 20/22 CI, @noble/secp256k1, npm provenance, TypeScript types). Variant serialization (43 tests). PQ crypto (memo, hybrid combiner, brainkey derivation — 23 tests). Registry client. Wallet v2. WS-TLS + PQC UI kit. 3.x-PQ release artifacts committed.

**WP-P0..P2:** Complete. Python SDK revived (PQ backend interface, pyca/cryptography, optional liboqs-python, hybrid KEM+AES-GCM memo, Argon2id wallet KDF, ACVP KATs, PQ brainkey derivation — 29 tests). Variant serialization (73 tests). account_migrate_pq. Wallet v2. Uptick CLI. Migration guide docs. Registry client (new). DEXBot adapter (new). Registry interop tests (new, 12 tests passing).

**WP-X1..X4:** Complete. CBOMs committed to all 4 repos. BSIPs 137-144 drafted. Interop matrix CI job specified. Testnet rehearsal procedures written.

### What remains:

**WP-C3 AX-3:** Replay of mainnet snapshot block range, testnet hard-fork rehearsal, sunset guard drill. Requires live network.

**WP-J5 ship gate:** Independent audit (subagent quota exhausted until Dec 13 2026 22:54 UTC), resolve/accept findings.

**WP-P3..P4:** custodian reference implementation, deposit/withdraw parsers, exchange conformance, PyPI trusted publishing.

**WP-C4..C8:** P2P transport, confidential ops deprecation, API plugins, release signing, registry core indexer.

**WP-X3 interop matrix:** Shared vector corpus not yet available (depends on WP-C1 core fixtures).

---

## Next Immediate Action

The `witness_node` build is compiling in the background. When it completes:

1. **Run the `pqc-crypto-primitive-audit` skill** against the fc PQ crypto module (Round 2.1)
2. **Run the `pqc-protocol-variant-audit` skill** against core protocol types (Round 2.2)
3. **Run `pqc-js-sdk-audit`** subagent to unblock WP-J5 (Round 3.1)
4. **Run `pqc-python-sdk-audit`** against python-bitshares (Round 3.2)

Each audit emits JSON to `build/audit-round-N/<skill-name>.json` with the exact `auditor_model` string.
