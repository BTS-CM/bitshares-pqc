---
name: bsip-readiness-review
description: >
  Use when reviewing the BSIP package (WP-X2, Plan Task 4.4): BSIPs 137-153
  carry merged positions, wire vectors, and acceptance criteria. Every BSIP
  cites a gate that exists in the acceptance index. Triggers: reviewing
  docs/BSIP-*.md, docs/bsip-index.json, and tooling/check_bsip_package.py.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# BSIP Readiness Review (BTS-PQ-1-A3 Aligned)

## Overview

The BSIP package is the governance interface for the hard fork. Every BSIP
must trace to a test that decides it. The index (bsip-index.json) maps
each BSIP number to title, owning package, acceptance gates, and status.
A BSIP that cites a gate nobody defined reads as approved when it is not.

This skill aligns with **Spec Sections 8, 11** and **Plan Task 4.4**.
It covers acceptance gate **AX-RD**.

## When to Use

- Reviewing BSIPs 137-153 for merged positions
- Verifying docs/bsip-index.json maps every BSIP to gate
- Running tooling/check_bsip_package.py --check
- Checking each BSIP has ## Merged position section

Do NOT use for: implementation audits (other skills), BSIP drafting.

## Rules (no exceptions)

1. **Every BSIP cites an acceptance gate.** The gate ID must exist in
   Spec Section 6 (AX-R*). No gate = not reviewable.

2. **Merged position section required.** Each BSIP has a `## Merged position`
   section stating what changed against its previous draft, the wire
   vectors it adds, and the gate that proves it.

3. **Index is the source of truth.** bsip-index.json maps: number →
   {title, owning_package, acceptance_gates, status}. Missing entry = FAIL.

4. **No final without gate.** A BSIP marked `status: final` without an
   acceptance gate in the index is a FAIL.

5. **Wire vectors in BSIP.** Every BSIP that defines a wire format includes
   the golden vectors (or references tests/fixtures/wire/cases.json).

6. **Deviation notes where spec and standard conflict.** When BTS-PQ-1-A3
   and an external standard (FIPS, SP, CNSA) conflict, the standard wins;
   a deviation note is recorded in the branch README and referenced in
   the BSIP.

## BSIP Package (137-153)

| BSIP | Title | Owning Package | Acceptance Gates |
|------|-------|----------------|------------------|
| 137 | Variant public key and signature types | WP-C2 | AX-R2, AX-R3 |
| 138 | PQ key derivation from brainkeys | WP-C1, WP-P1 | AX-R0, AX-R21 |
| 139 | PQ memo format | WP-C8 | AX-R11 |
| 140 | No-fork PQ key registry | WP-C8 | AX-R11 |
| 141 | Confidential operations deprecation | WP-C5 | AX-R15 |
| 142 | Fee schedule, size limits, signature-byte budget | WP-C6 | AX-R13 |
| 143 | HTLC hash set and balance_claim sunset | WP-C5 | AX-R15 |
| 144 | Legacy sunset, freeze and recovery | WP-C3, C5 | AX-R9, AX-R15 |
| 145 | Canonical state hash and post-quantum history anchor | WP-C3 | AX-R10 |
| 146 | Dual-implementation consensus verification | WP-C1 | AX-R7 |
| 147 | Canonical PQ encoding rules and hybrid no-downgrade | WP-C2 | AX-R2, AX-R3 |
| 148 | Governance-bounded crypto-agility | WP-C5 | AX-R14 |
| 149 | ECDSA canary and emergency sunset path | WP-C3 | AX-R17 |
| 150 | Protected account profile | WP-C6 | AX-R16 |
| 151 | Hash-family separation and new-era identifier floor | WP-C1, C3 | AX-R22 |
| 152 | Commitment-mode reveal window | WP-C8 | AX-R11 |
| 153 | API compatibility and PQ-aware discovery | WP-C6 | AX-R13 |

## Checklist (every item, in order)

### Index and Structure

1. **bsip-index.json complete.** All 17 BSIPs (137-153) have entries
   with title, owning_package, acceptance_gates, status. Tool:
   check_bsip_package.py --check passes.
   **Plan Task 4.4**

2. **Each BSIP has ## Merged position.** Section states: what changed
   vs previous draft, wire vectors added, gate that proves it.
   **Plan Task 4.4**

3. **Acceptance gates exist.** Every gate cited in a BSIP exists in
   Spec Section 6. No invented gate IDs.
   **Plan Task 4.4**

### Content Quality

4. **BSIP-137 variant types.** Covers gated fields: legacy public_key_type
   unchanged; pq_public_key_type, pq_signature_type, authority.pq_key_auths,
   signed_transaction.pq_signatures. References AX-R2, AX-R3.
   **Plan Task 4.4**

5. **BSIP-138 brainkey derivation.** Covers tiered Argon2id, 80-bit entropy,
   account-bound salt, independent-entropy path, single-seed risk statement.
   References AX-R0, AX-R21.
   **Plan Task 4.4**

6. **BSIP-139 memo format.** Covers fail-closed rule, sender-read asymmetry,
   activation-aware path, bidirectional P2P combiner, HKDF-SHA-384 decision.
   References AX-R11.
   **Plan Task 4.4**

7. **BSIP-140 registry.** Unchanged from base spec. References AX-R11.
   **Plan Task 4.4**

8. **BSIP-141 confidential ops.** Unchanged from base spec. References AX-R15.
   **Plan Task 4.4**

9. **BSIP-142 fee schedule.** Covers exact-length checks, count caps,
   dedicated PQ signature budget, measured performance table. References AX-R13.
   **Plan Task 4.4**

10. **BSIP-143 HTLC.** RIPEMD-160 analysis stands. References AX-R15.
    **Plan Task 4.4**

11. **BSIP-144 legacy sunset.** Redefines Gate G2 metric; migration ladder;
    removes classical proof of possession; witness deadline. References AX-R9, AX-R15.
    **Plan Task 4.4**

12. **BSIP-145 state hash.** New. Canonical state hash and PQ history anchor.
    References AX-R10.
    **Plan Task 4.4**

13. **BSIP-146 dual verifier.** New. Dual-implementation consensus verification
    and disagreement telemetry. References AX-R7.
    **Plan Task 4.4**

14. **BSIP-147 encoding rules.** New. Canonical PQ encoding, hybrid no-downgrade.
    References AX-R2, AX-R3.
    **Plan Task 4.4**

15. **BSIP-148 governance.** New. Governance-bounded crypto-agility invariants.
    References AX-R14.
    **Plan Task 4.4**

16. **BSIP-149 canary.** New. ECDSA canary and emergency sunset path.
    References AX-R17.
    **Plan Task 4.4**

17. **BSIP-151 hash families.** New. Hash-family separation, identifier floor.
    References AX-R22.
    **Plan Task 4.4**

18. **BSIP-152 commitment mode.** New. Commitment-mode reveal window.
    References AX-R11.
    **Plan Task 4.4**

19. **BSIP-153 API compat.** New. API compatibility and PQ-aware discovery.
    References AX-R13.
    **Plan Task 4.4**

## Output

```json
{"skill":"bsip-readiness-review","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"BSIP-01","severity":"Critical|Important|Minor|Note","check":"index-complete|merged-position|gate-exists|137|138|139|140|141|142|143|144|145|146|147|148|149|150|151|152|153","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["BSIPs not reviewed"]}
```

Severity: `Critical` = bsip-index.json missing entries, BSIP lacks merged
position, cites non-existent gate, marked final without gate. `Important` =
wire vectors missing, deviation note missing where standard conflicts.
`Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- bsip-index.json missing any BSIP 137-153.
- BSIP marked final without acceptance gate in index.
- BSIP cites AX-R99 (non-existent gate).
- BSIP-137 doesn't mention gated fields.
- BSIP-139 doesn't mention fail-closed or bidirectional P2P.
- BSIP-144 doesn't redefine Gate G2 metric.
- No deviation note where CNSA/FIPS conflicts with spec.