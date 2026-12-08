---
name: audit-director
description: >
  Use when coordinating all audit rounds for BTS-PQ-1-A3: aggregates
  findings, tracks baselines/diffs, verifies auditors never committed,
  and closes gates. This is the master coordination skill.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Audit Director (BTS-PQ-1-A3 Aligned)

## Overview

The audit director orchestrates all audit rounds. It does not audit
code directly — it coordinates the skills, aggregates JSON outputs,
tracks git baselines before/after each round, and verifies the gate
closure conditions.

This skill aligns with **tooling/AUDIT_PLAN.md** and **all plan tasks**.
It ensures the audit process itself is auditable.

## When to Use

- Starting a new audit round
- Aggregating findings from completed skills
- Verifying baseline/diff discipline
- Closing a phase gate
- Generating the audit summary report

## Rules (no exceptions)

1. **Every skill runs in its own round.** No combining skills in one
   round. Each emits JSON to build/audit-round-N/<skill-name>.json.

2. **auditor_model mandatory.** Every JSON output carries the exact
   LLM model string that performed the work. Missing = rejected at
   aggregation.

3. **Baselines recorded.** `git rev-parse HEAD` before each round.
   Diff after round verifies auditor never committed.

4. **Critical/Important closed before gate.** No phase gate passes with
   unresolved Critical/Important findings.

5. **Findings tracked to resolution.** Every finding has: ID, severity,
   checklist item, description, file:line, remediation, status
   (OPEN/FIXED/DEFERRED). Deferred items go to FIXME.md with session
   ID and timestamp.

## Round Structure (from AUDIT_PLAN.md)

### Round 0: Preflight & Build Baseline
- `compile-matrix-gate`
- `build-feasibility-audit`

### Round 1: FC Core Crypto & Constant-Time
- `pqc-crypto-primitive-audit`
- `side-channel-timing-audit`
- `pqc-protocol-variant-audit`

### Round 2: Wire Integrity & Format Gating
- `legacy-coexistence-invariance-audit`
- `cross-branch-merge-audit`
- `hardfork-upgrade-safety-audit`

### Round 3: PQ Authority & Witness
- `pqc-crypto-primitive-audit` (re-run)
- `pqc-protocol-variant-audit` (re-run)
- `consensus-determinism-audit`
- `pqc-protocol-variant-audit` (re-run)
- `crypto-agility-audit`
- `pqc-key-backup-recovery-audit`
- `api-surface-audit`

### Round 4: Data Paths, Memo, P2P, Anchor, Governance
- `pqc-memo-registry-audit`
- `pqc-p2p-transport-audit`
- `pqc-memo-registry-audit` (re-run)
- `crypto-agility-audit` (re-run)
- `pqc-crypto-primitive-audit` (re-run)
- `side-channel-timing-audit` (re-run)
- `pqc-wallet-v2-audit`

### Round 5: Client Fidelity & Replay
- `pqc-js-sdk-audit`
- `pqc-python-sdk-audit`
- `replay-soak-audit`
- `bsip-readiness-review`

### Round 6: Threat Model & Formal Verification
- `formal-verification-audit`
- `attack-tree-redteam-audit`
- `side-channel-timing-audit` (final)
- `pqc-release-supply-chain`
- `pqc-cbom-inventory`

### Round 7: Final Gate
- `verification-before-completion`
- `production-readiness-gate`
- `requesting-code-review`

## Aggregation Process

1. **Collect JSONs.** After each round, collect all
   build/audit-round-N/*.json.

2. **Verify auditor_model.** Every JSON has exact model string.
   Reject if missing or placeholder.

3. **Verify baselines.** For each round, baseline_commit != post_commit
   only for dispatcher commits. Auditor commits = FAIL.

4. **Aggregate findings.** Group by severity, checklist item, file.
   Track OPEN → FIXED → VERIFIED.

5. **Gate decision.** Phase gate = GO only when:
   - All skills in round report GO or GO_WITH_CONDITIONS
   - All Critical/Important findings FIXED or VERIFIED
   - No auditor commits
   - Evidence artifacts exist (logs, diffs, vectors)

6. **Publish summary.** build/audit-round-N/SUMMARY.json with:
   - Round number, date, skills run
   - Findings by severity
   - Gate decision
   - Next round plan

## Output

```json
{"skill":"audit-director","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","round":<N>,"skills_run":["skill1","skill2"],"baseline_commit":"<HEAD before>","post_commit":"<HEAD after>","aggregated_findings":[{"id":"AD-01","severity":"Critical|Important|Minor","source_skill":"<skill>","checklist_item":"<item>","finding":"<desc>","file:line":"<loc>","remediation":"<fix>","status":"OPEN|FIXED|VERIFIED|DEFERRED"}],"gate_decision":"GO|GO_WITH_CONDITIONS|NO_GO","gate_conditions":["..."],"next_round":<N+1>,"timestamp":"<ISO 8601>"}
```

## Red Flags — STOP and verify

- Skill output missing auditor_model.
- Auditor committed code (baseline != post_commit for auditor).
- Phase gate closed with Critical/Important findings OPEN.
- Evidence artifacts missing (no logs, vectors, diffs).
- Findings not tracked to resolution.
- FIXME.md not updated for deferred items.