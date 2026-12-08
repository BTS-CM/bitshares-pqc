---
name: attack-tree-redteam-audit
description: >
  Use when auditing the PQC threat model and priced attacks (continuous):
  harvest-now-decrypt-later (SNDL), classical key theft, hybrid downgrade,
  agility abuse, governance capture, and supply chain. Triggers: reviewing
  the threat model document, security-target.md, and the attack tree.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Attack Tree & Red Team Audit (BTS-PQ-1-A3 Aligned)

## Overview

The attack tree prices every plausible attack against the PQC design.
An attack without a price is a speculation. This audit verifies the
threat model covers: SNDL memo window, classical key theft during
transition, hybrid downgrade, agility abuse, governance capture, and
supply chain compromise.

This skill aligns with **Spec Sections 4.15, 12** and **Plan continuous**.
It covers acceptance gates **AX-R19, AX-R20**.

## When to Use

- Reviewing the attack tree document (docs/attack-tree.md)
- Pricing each attack vector in USD (compute, time, access)
- Verifying mitigations map to each attack
- Checking security-target.md lists non-guarantees

Do NOT use for: implementation correctness (other skills), BSIP review.

## Rules (no exceptions)

1. **Every attack has a price.** Compute cost (USD), time, and access
   required. "Theoretical" without price = not in tree.

2. **SNDL memo window priced.** Harvest-now-decrypt-later on classical
   memos: cost = storage + future quantum computer. Mitigation: PQ1
   memo registry closes window before fork.

3. **Classical key theft during transition priced.** Attacker steals
   active key before migration. Cost = phishing/malware. Mitigation:
   wallet v2 Argon2id, protected profile, migration deadline.

4. **Hybrid downgrade priced.** Attacker forces classical-only path.
   Cost = network position. Mitigation: fail-closed memo, pq_required
   P2P, latch cannot be cleared.

5. **Agility abuse priced.** Governance disables last PQ family.
   Cost = witness capture. Mitigation: governance floors in evaluator.

6. **Governance capture priced.** 51% witness capture to change
   parameters. Cost = stake. Mitigation: supermajority + floors.

7. **Supply chain priced.** Malicious dependency injects backdoor.
   Cost = maintainer compromise. Mitigation: dual LMS+ML-DSA signing,
   CBOM, reproducible builds.

8. **Single-seed compromise priced.** Brainkey theft = all keys.
   Cost = malware/phishing. Mitigation: independent entropy option.

## Checklist (every item, in order)

### Attack Tree Coverage

1. **SNDL memo window.** Attack: record classical memos now, decrypt
   with future quantum computer. Price: storage cost + quantum computer
   access. Mitigation: PQ1 registry (WP-C8) shipped months before fork.
   Evidence: docs/attack-tree.md, security-target.md.
   **Continuous**

2. **Classical key theft.** Attack: steal active key during transition
   window. Price: phishing/malware cost. Mitigation: wallet v2 Argon2id
   tiers, protected profile (WP-C6), migration deadline (WP-C5).
   Evidence: docs/attack-tree.md.
   **Continuous**

3. **Hybrid downgrade.** Attack: force classical path for memo or P2P.
   Price: MITM network position. Mitigation: fail-closed memo, pq_required
   P2P, activation latch.
   Evidence: docs/attack-tree.md.
   **Continuous**

4. **Agility abuse.** Attack: governance vote disables ML-DSA-87.
   Price: witness capture. Mitigation: governance floors (validator
   rejects disabling last PQ family).
   Evidence: docs/attack-tree.md, committee_member_evaluator.cpp.
   **Continuous**

5. **Governance capture.** Attack: 51% witness capture changes params.
   Price: stake acquisition. Mitigation: supermajority vote, floors,
   canary emergency sunset.
   Evidence: docs/attack-tree.md.
   **Continuous**

6. **Supply chain.** Attack: malicious dependency in build. Price:
   maintainer compromise. Mitigation: dual LMS+ML-DSA release signing,
   CBOM per repo, reproducible builds.
   Evidence: docs/attack-tree.md, tooling/generate_cbom.py.
   **Continuous**

7. **Single-seed compromise.** Attack: brainkey theft = all keys.
   Price: malware/phishing. Mitigation: independent entropy option
   (OS entropy mixed via HKDF-SHA-384).
   Evidence: docs/attack-tree.md, security-target.md.
   **Continuous**

### Mitigation Verification

8. **Every mitigation implemented.** For each attack in tree, the
   mitigation is implemented and tested. No "planned" mitigations.
   Evidence: cross-reference attack tree → implementation tasks.
   **Continuous**

9. **Security-target non-guarantees match tree.** The seven limits in
   security-target.md correspond to priced attacks with mitigations.
   Evidence: security-target.md.
   **Continuous**

## Output

```json
{"skill":"attack-tree-redteam-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"AT-01","severity":"Critical|Important|Minor|Note","check":"sndl|key-theft|hybrid-downgrade|agility-abuse|governance-capture|supply-chain|single-seed|mitigations-implemented","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["attacks not priced"]}
```

Severity: `Critical` = attack in tree without price, mitigation not
implemented, non-guarantee in security-target without priced attack.
`Important` = price unrealistic, mitigation partial. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- Attack tree has "theoretical" attacks without USD price.
- SNDL window not priced (mitigation is the whole point of PQ1).
- Hybrid downgrade not priced (pq_required is the mitigation).
- Agility abuse not priced (governance floors are the mitigation).
- Supply chain not priced (dual signing is the mitigation).
- Single-seed not priced (independent entropy is the mitigation).
- Mitigation claimed but not implemented/tested.