---
name: formal-verification-audit
description: >
  Use when auditing the authority satisfaction formal model (Plan Task 0.5):
  Python BFS and TLA+ TLC cross-check on distinct-state count for every
  configuration. Triggers: reviewing formal/pq_authority/PQAuthority.tla,
  formal/pq_authority/model.py, and formal/pq_authority/run.sh.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Formal Verification Audit (BTS-PQ-1-A3 Aligned)

## Overview

The authority rule is the one place a bug silently authorizes a spend
on a live chain. The state space is small enough to exhaust, so the
model is checked by two independent tools in minutes. This audit
verifies the Python BFS and TLA+ TLC agree on distinct-state count.

This skill aligns with **Spec Section 4.12** and **Plan Task 0.5**.
It covers acceptance gate **AX-R18**.

## When to Use

- Reviewing formal/pq_authority/PQAuthority.tla (TLA+ spec)
- Reviewing formal/pq_authority/model.py (Python BFS)
- Running formal/pq_authority/run.sh (cross-check)
- Checking CI fails when checkers disagree

Do NOT use for: implementation audit (consensus-determinism-audit),
replay (replay-soak-audit).

## Rules (no exceptions)

1. **Model authority satisfaction only.** State = (classical_weight,
   pq_weight, threshold, used_classical, used_pq). Transitions add
   one classical sig, one PQ sig, or one hybrid sig (adds both).

2. **Python BFS explores breadth-first.** Counts distinct states.
   Outputs count per configuration.

3. **TLA+ TLC model checks.** Same state space, same transitions.
   Outputs distinct state count per configuration.

3. **Cross-check diffs counts.** run.sh runs both, parses counts,
   diffs them. CI fails when they differ.

4. **First property: NoClassicalOnlySpend.** When threshold >
   classical_weight AND threshold > pq_weight, no classical-only or
   PQ-only path reaches threshold. Asserted in Python and as TLA+
   invariant.

5. **Configs file.** formal/pq_authority/configs/ lists every
   configuration (weight combinations) to check.

## Checklist (every item, in order)

### Model and Cross-Check

1. **Python BFS model.** formal/pq_authority/model.py implements
   state space exploration. Outputs distinct-state count per config.
   **Plan Task 0.5**

2. **TLA+ spec.** formal/pq_authority/PQAuthority.tla specifies
   same state machine. TLC model checker runs. Outputs distinct-state
   count per config.
   **Plan Task 0.5**

3. **run.sh cross-check.** Runs both, parses counts, diffs. Exits 0
   when equal. CI fails when non-zero. Evidence: run.sh.
   **Plan Task 0.5**

### Property Verification

4. **NoClassicalOnlySpend invariant.** When threshold >
   classical_weight AND threshold > pq_weight, no classical-only or
   PQ-only path reaches threshold. Python assert + TLA+ invariant.
   Evidence: model.py and PQAuthority.tla.
   **Plan Task 0.5**

5. **Configs exhaustive.** formal/pq_authority/configs/ lists every
   weight/threshold combination that can occur on chain. No config
   missing.
   **Plan Task 0.5**

## Output

```json
{"skill":"formal-verification-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"FV-01","severity":"Critical|Important|Minor|Note","check":"python-bfs|tla-spec|run-sh-cross-check|noclassicalonlyspend|configs-exhaustive","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["configs not checked"]}
```

Severity: `Critical` = Python and TLC counts disagree, NoClassicalOnlySpend
violated, configs missing. `Important` = run.sh not in CI, model checks
extra properties not in spec. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Python and TLC state counts disagree.
- NoClassicalOnlySpend invariant fails.
- Model includes serialization, fees, database, or network (too broad).
- run.sh not in CI or doesn't fail on disagreement.
- Configs file missing weight/threshold combinations.