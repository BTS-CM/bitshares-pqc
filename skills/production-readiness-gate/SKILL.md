---
name: production-readiness-gate
description: >
  Use when closing Gate G1 (Plan Tasks 7.1, 7.2): core RC replay-validated,
  JS 3.x-PQ + Python 0.8-PQ released with 30 days testnet use, 80% of
  witnesses committed, two explorers rendering PQ txs, exchange conformance
  passing, rollback rehearsed. Triggers: reviewing Gate G1 checklist.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Production Readiness Gate (Gate G1) Audit (BTS-PQ-1-A3 Aligned)

## Overview

Gate G1 is the fork activation gate. It is not a date — it is a set of
evidence-based conditions. This audit verifies every G1 condition is
met with evidence, not claims.

This skill aligns with **Spec Section 10** and **Plan Task 7.2**.
It covers acceptance gate **Gate G1** (all AX-R* rolled up).

## When to Use

- Verifying core RC replay-validated on mainnet snapshot
- Checking JS 3.x-PQ and Python 0.8-PQ released with 30 days testnet
- Confirming 80% of witnesses committed to upgrade
- Verifying two explorers render PQ transactions
- Checking exchange conformance test passing
- Confirming rollback rehearsal executed

Do NOT use for: implementation audits (other skills), BSIP review.

## Rules (no exceptions)

1. **Core RC replay-validated.** Recorded mainnet log replays to
   expected head with stated coverage (AX-R23). State hash matches
   independent reference (AX-R10).

2. **JS 3.x-PQ released.** bitshares-js 3.x-PQ on npm with provenance.
   30 days on testnet with active PQ transactions. Fee schedule,
   governance, envelope, weight, status all byte-identical to corpus
   (AX-RJ).

3. **Python 0.8-PQ released.** python-bitshares 0.8-PQ on PyPI with
   trusted publishing. 30 days on testnet. Same five surfaces as JS
   (AX-RP).

4. **80% witnesses committed.** 80% of active witnesses (by vote weight)
   have published PQ signing keys and signaled upgrade readiness.
   Evidence: witness_pq_keys.json on chain or signed statements.

5. **Two explorers render PQ txs.** Two independent block explorers
   (e.g., bitsharescan, cryptofresh, or self-hosted) correctly display
   PQ operations, authorities, and signatures.

6. **Exchange conformance passing.** Reference exchange sandbox
   (or two production exchanges) successfully: deposit PQ-signed tx,
   withdraw with PQ authority, query PQ balances, submit PQ proposals.

7. **Rollback rehearsed.** Documented rollback procedure executed on
   testnet: activate fork, detect critical issue, revert to pre-fork
   state, verify chain continues. Evidence: rollback-rehearsal.log.

8. **Nightly assurance green 7 days.** .github/workflows/nightly-pq.yml
   green for 7 consecutive days (ASan, UBSan, KAT, timing, citation,
   replay).

## Checklist (every item, in order)

### Gate G1 Conditions

1. **Core RC replay validated.** tooling/replay_mainnet_log.py passes;
   state hash matches Python reference; coverage scope documented.
   Evidence: replay log, state hash comparison.
   **Plan Task 4.3**

2. **JS 3.x-PQ on testnet 30 days.** npm package with provenance;
   testnet transactions include PQ ops; all AX-RJ surfaces pass.
   Evidence: npm package page, testnet explorer links.
   **Plan Task 4.1**

3. **Python 0.8-PQ on testnet 30 days.** PyPI package with trusted
   publishing; testnet transactions include PQ ops; all AX-RP surfaces
   pass.
   Evidence: PyPI page, testnet explorer links.
   **Plan Task 4.2**

4. **80% witnesses committed.** 80% of active witness vote weight has
   PQ signing key registered and signaled ready. Evidence: chain query
   or signed witness statements.
   **Plan Task 7.2**

5. **Two explorers render PQ.** Two independent explorers correctly
   display: PQ operations, PQ authorities, PQ signatures, PQ memos.
   Evidence: explorer URLs with example PQ transactions.
   **Plan Task 7.2**

6. **Exchange conformance passing.** Reference sandbox or two production
   exchanges: deposit PQ tx, withdraw PQ authority, query PQ balance,
   submit PQ proposal. All pass.
   Evidence: exchange test report.
   **Plan Task 7.2**

7. **Rollback rehearsed.** Rollback procedure documented and executed
   on testnet. Chain reverted to pre-fork state and continued.
   Evidence: rollback-rehearsal.log.
   **Plan Task 7.2**

8. **Nightly assurance 7 days green.** .github/workflows/nightly-pq.yml
   green for 7 consecutive days (ASan, UBSan, KAT, timing, citation,
   replay).
   Evidence: workflow run history.
   **Plan Task 0.6**

## Output

```json
{"skill":"production-readiness-gate","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PR-01","severity":"Critical|Important|Minor|Note","check":"core-replay|js-released|py-released|witnesses-80|explorers-2|exchange-conformance|rollback-rehearsed|nightly-7days","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["conditions not verified"]}
```

Severity: `Critical` = any G1 condition FAIL. `Important` = condition
QUALIFIED (partial evidence). `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Core replay not validated (or "tests pass" without replay log).
- JS or Python not on testnet for 30 days.
- Witness commitment < 80% by vote weight.
- Only one explorer renders PQ txs.
- Exchange conformance not tested (or "simulated").
- Rollback not rehearsed (only documented).
- Nightly assurance not green for 7 consecutive days.
- Gate closed on "code compiles" or "date passed".