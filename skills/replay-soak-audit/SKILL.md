---
name: replay-soak-audit
description: >
  Use when auditing mainnet snapshot replay at pq3 (WP-X4, Plan Task 4.3):
  recorded block log replays to expected head, state hash matches
  reference, and coverage limits are stated. Triggers: reviewing
  tooling/replay_mainnet_log.py, docs/evidence/replay-scope.md, and
  the replay CI workflow.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Replay Soak Audit (BTS-PQ-1-A3 Aligned)

## Overview

Replay is the only test that reads real historical bytes. A 35,000-block
log with stated coverage limits is evidence. A claim that "the suite
passes" is not. This audit verifies: recorded log replays to expected
head, state hash matches independent reference, and every uncovered
operation is documented.

This skill aligns with **Spec Sections 6, 10** and **Plan Task 4.3**.
It covers acceptance gate **AX-R23**.

## When to Use

- Running tooling/replay_mainnet_log.py against recorded block log
- Verifying state hash matches tooling/state_hash_reference.py
- Checking docs/evidence/replay-scope.md states coverage limits
- Validating .github/workflows/replay.yml CI job

Do NOT use for: unit tests (other skills), formal verification
(formal-verification-audit).

## Rules (no exceptions)

1. **Real block log required.** Replay uses a recorded mainnet block log
   (not generated). Log must contain at least: one witness operation,
   one memo, one authority update, one operation above tag 42.

2. **Head id must match.** Replay produces exact expected head block id.
   No "close enough".

3. **State hash matches reference.** C++ state hash at replay head matches
   tooling/state_hash_reference.py (Python independent implementation).

4. **Coverage limits stated.** docs/evidence/replay-scope.md names:
   block range, node version, build hash, every operation NOT covered.

5. **Failures reported, not filtered.** A block that fails to replay is
   reported with block number and offset. Not filtered out.

6. **Format serving verified.** Pre-activation blocks served in legacy
   format during replay. Test: pre_activation_block_serves_legacy_bytes.

## Checklist (every item, in order)

### Replay Execution

1. **Recorded log exists.** Mainnet block log with required operations
   (witness op, memo, authority update, op > tag 42). Evidence:
   tooling/replay_mainnet_log.py --log <path> finds them.
   **Plan Task 4.3**

2. **Replay to expected head.** python3 tooling/replay_mainnet_log.py
   --log <path> --expect-head <id> exits 0. Evidence: replay log.
   **Plan Task 4.3**

3. **State hash matches.** C++ database::compute_state_hash() at replay
   head == tooling/state_hash_reference.py output. Evidence: state hash
   comparison log.
   **Plan Task 4.3**

### Coverage and Evidence

4. **Coverage scope documented.** docs/evidence/replay-scope.md states:
   block range (e.g., "blocks 35,000,000 to 35,035,003"), node version
   (commit hash), build hash (toolchain), every operation NOT covered
   (e.g., "samet_fund ops not in log", "credit_deal ops not in log").
   **Plan Task 4.3**

5. **No filtered failures.** Any block that fails replay is reported
   with block number and offset in the replay log. Not silently skipped.
   **Plan Task 4.3**

6. **Format serving test passes.** pre_activation_block_serves_legacy_bytes
   passes during replay (pre-activation blocks served legacy).
   **Plan Task 1.9**

7. **CI job exists.** .github/workflows/replay.yml runs replay on push
   to main. Evidence: workflow file.
   **Plan Task 4.3**

## Output

```json
{"skill":"replay-soak-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"RS-01","severity":"Critical|Important|Minor|Note","check":"log-exists|head-match|state-hash-match|coverage-documented|no-filtered-failures|format-serving|ci-job","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["blocks not replayed"]}
```

Severity: `Critical` = head id mismatch, state hash mismatch, coverage
not documented, failures filtered. `Important` = log missing required
ops, CI job missing. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Replay uses generated blocks, not recorded mainnet log.
- Head id doesn't match expected.
- State hash differs from Python reference.
- Coverage scope not documented (or "100% covered" without proof).
- Failed blocks silently skipped.
- Format serving not tested during replay.
- No CI replay job.