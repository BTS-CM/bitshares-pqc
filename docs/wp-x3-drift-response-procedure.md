# WP-X3 Drift Response Procedure

## Purpose

The interop matrix (WP-X3) proves that core C++, bitshares-js, python-bitshares, and the BouncyCastle reference produce identical derived keys from identical brainkeys and identical serialized bytes for every operation carrying keys or signatures. Any implementation drift blocks all ship gates. This document defines what happens when a mismatch is detected.

## Trigger

A drift event is triggered when any interop CI run reports a mismatch between an implementation output and a canonical fixture in build/fixtures/. Mismatches include:

- byte-identical comparison failure on deterministic output (ML-DSA-87 public key, derived brainkey key, serialized bytes),
- shared-secret inequality on randomized output (ML-KEM-1024 encapsulation/decapsulation round-trip),
- verification failure (ML-DSA-87 signature does not verify under the matching public key),
- decapsulation failure (ML-KEM-1024 decapsulation does not recover the encapsulated shared secret).

## Response steps

### 1. CI marks the job failed

The failing backend job is marked `failed` in GitHub Actions. A drift report is written to `build/audit-round-N/interop-drift-<runid>.json` and uploaded as an artifact. The aggregate job fails, which fails the required status check `WP-X3 Interop Matrix`.

### 2. Ship gates are blocked

No ship gate may proceed while a drift mismatch is open. Blocked gates include, at minimum:

- WP-J5 (bitshares-js 3.x-PQ release),
- WP-P4 (python-bitshares 0.8-PQ release),
- WP-C7 (PQ release signing),
- WP-C3 (mainnet hard fork activation),
- any gate gated by AX-J1, AX-P0..P4, or AX-X1..X4.

No workaround or "close enough" acceptance is permitted. The merge queue is blocked by the failing required status check.

### 3. Investigate the drift

The assignee reviews the drift report, which must include:

- backend name and version,
- construction name (mldsa87-sign, mlkem1024-encaps, brainkey-derivation, serialization, etc.),
- fixture file and path,
- expected output (canonical fixture),
- actual output (implementation produced),
- first byte offset of divergence (for byte comparisons).

### 4. Fix the implementation

The owner repo fixes its implementation to match the canonical fixture. Rules:

- Fixtures are never changed to match an implementation.
- If BSIP-138 or BSIP-139 change, fixtures are regenerated and the interop job re-run before any dependent work.
- The fix must make all four implementations byte-identical against the same fixture.

### 5. Re-run and unblock

The CI job must re-run green on all six backends. Only then does the required status check pass and ship gates unblock. The drift report is archived in `build/audit-round-N/` as evidence.

## Drift report format

```json
{
  "schema": "interop-drift/v1",
  "run_id": "<unique run id>",
  "timestamp": "2026-12-07T00:00:00Z",
  "backend": "openssl|aws-lc|liboqs|noble|pyca|bouncycastle",
  "construction": "mldsa87-sign|mlkem1024-encaps|brainkey-derivation|serialization|...",
  "fixture": "build/fixtures/<path>.json",
  "verdict": "DRIFT",
  "expected": "<hex or base64>",
  "actual": "<hex or base64>",
  "first_divergence_byte": <integer or null>,
  "evidence": "build/audit-round-N/interop-drift-<runid>.json"
}
```

## Severity classification

| Severity | Definition |
|----------|------------|
| Critical | Any implementation drift on a consensus-critical construction (ML-DSA-87, ML-KEM-1024, hybrid combiner, brainkey derivation, serialization). Blocks all ship gates. |
| Important | A backend missing from the matrix, CI job not running all constructions, or brainkey derivation mismatch between two clients. Blocks ship gates until resolved. |
| Minor/Note | Fixture naming or doc deltas. Does not block ship gates but must be fixed before the next release. |

## Escalation

If drift is not resolved within 5 business days, the issue is escalated to the build dispatcher and recorded in FIXME.md with a `frontend` tag if it involves cryptographic primitives the assignee cannot verify. Frontier crypto work (ML-DSA-87 constant-time signing, ML-KEM-1024, SLH-DSA state management) is bowled out to a frontier model or human expert per AGENTS.md culture rules.

## Audit output

Any machine-readable audit output from this procedure carries `auditor_model` with the exact LLM model string (AGENTS.md §11).
