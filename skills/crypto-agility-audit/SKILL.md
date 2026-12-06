---
name: crypto-agility-audit
description: >
  Use when auditing crypto-agility for BTS-PQ-1: the variant registry,
  CNSA 2.0 anchor suite (ML-DSA-87, ML-KEM-1024, AES-256-GCM, SHA-384,
  LMS), agility slots (HQC after FIPS 207, FN-DSA after FIPS 206, SLH-DSA
  opt-in escape hatch), pin-vs-migration mapping, and the prohibition that
  no algorithm is depended upon before its standard is final. Triggers:
  reviewing the variant registry, chain config externalization, protocol
  negotiation downgrade protection, and agility-slot governance.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Crypto-Agility Audit (BTS-PQ-1)

## Overview

Cryptography expires. Audit what happens the day an algorithm in the
design weakens — and whether the system can migrate without breaking
itself. For BTS-PQ-1, the end-state suite is CNSA 2.0-aligned with
explicit agility slots. The transition state is hybrid in both directions
(classical + post-quantum, both legs verified). The agility slots are
designated landing zones for future algorithms (HQC after FIPS 207,
FN-DSA after FIPS 206) that MUST NOT be depended upon before their
standards are final. Every algorithm choice is externalized into chain
parameters/config, not compiled assumptions.

## When to Use

- Auditing the variant registry (tags for ML-DSA-87, ML-DSA-65, SLH-DSA,
  SHA-256 commitment, reserved HQC/FN-DSA slots)
- Reviewing chain config externalization (no hard-coded key/sig sizes)
- Checking protocol negotiation downgrade protection (P2P handshake,
  peer hello extensions)
- Verifying agility-slot governance (BSIP process owns the registry;
  adding an algorithm is a governance act with test vectors and an
  interop matrix run)
- Confirming no algorithm is depended upon before its standard is final
  (no HQC before FIPS 207, no FN-DSA before FIPS 206, no HashML-DSA,
  no HSS/XMSSMT)
- Auditing the quantum horizon paragraph: which components fall first to
  a CRQC, the exposure window, and whether migration vehicles could carry
  PQC replacements

Do NOT use for: auditing a specific primitive implementation (use
pqc-crypto-primitive-audit), or consensus determinism
(consensus-determinism-audit).

## Rules (no exceptions)

1. **No hard-coded key or signature sizes.** All lengths derive from the
   variant registry. No magic constants (2592, 4627, 1568, 33, 65) in
   consensus code.
2. **Algorithm choices externalized.** Chain parameters/config, not
   compiled assumptions. Adding an algorithm is a parameter change plus a
   library update, not a rewrite.
3. **Every protocol negotiation has downgrade protection.** P2P handshake
   and peer hello extensions must fail closed on downgrade.
4. **Variant registry reserves tags for HQC and FN-DSA.** Adoption is a
   governance act with test vectors and an interop matrix run, mirroring
   how this spec's algorithms were added.
5. **No dependency before final standard.** HQC not depended upon before
   FIPS 207 (~2027); FN-DSA not before FIPS 206 (draft); HashML-DSA
   disallowed by CNSA 2.0; HSS/XMSSMT disallowed; stateful LMS/XMSS never
   for account keys.
6. **SLH-DSA is opt-in escape hatch only.** Non-CNSA, fee premium,
   explicit warning; not a recommended default for any authority tier.

## Checklist (every item, in order)

1. **Algorithm inventory.** Every cryptographic assumption in the design:
   signatures (ML-DSA-87, ML-DSA-65, SLH-DSA, legacy secp256k1), KEM
   (ML-KEM-1024, legacy ECDH/X25519), symmetric (AES-256-GCM), hashing
   (SHA-384, SHA-512, HKDF-SHA-384), release signing (LMS), HTLC hashes
   (sha256, sha384), identifiers (ripemd160 legacy, SHA-384 new). Each
   gets: assumption name, strength margin today, and what breaks first if
   it weakens.
2. **Migration vehicles.** For each algorithm: is there a shipped
   migration path (variant types, key rotation, op versioning, sunset
   gate)? A primitive with no migration vehicle is a finding.
3. **Agility vs stability tension.** Consensus pins algorithms
   (legacy-verify-forever for historical blocks); security demands
   replacing them. Map exactly which pins exist and what breaks them:
   versioned ops, sunset heights, dual-verify windows. Confirm wire/tag
   stability pins exist and pass at the frozen tips.
4. **Pin-vs-migration map.** An unpinned migration is a fork risk; an
   unmigratable pin is a time bomb. Both directions checked.
5. **Agility slot provenance.** HQC (FIPS 207 expected ~2027) and FN-DSA
   (FIPS 206, draft) reserved as slots only; no dependency before
   standard final. SLH-DSA opt-in with fee premium and non-CNSA warning.
6. **Trusted-setup and parameter provenance.** Any setup ceremony, initial
   parameters, or hash-to-curve choices: who generated them, is the toxic
   waste destroyed or multi-party, can a verifier reproduce the parameters
   from source? Setup-free designs set the bar.
7. **Quantum horizon note.** Honest assessment: which components fall
   first to a CRQC (all discrete-log: secp256k1 keys, signatures, ECDH,
   range proofs), what the exposure window is (long-lived blind outputs
   vs 3s ephemeral), and whether migration vehicles could carry PQC
   replacements. One paragraph, no hype, no dismissal.
8. **Longevity without heroics.** Year-3 steady state: which security
   properties hold on autopilot (bonds, caps, halts, timelocks) and which
   need ongoing human excellence (drills, reviews, fee politics)? Every
   hero-dependent property gets a mechanization proposal or an accepted
   risk label.

## Output

```json
{"skill":"crypto-agility-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"AGI-01","severity":"Critical|Important|Minor|Note","check":"break-first|migration-vehicle|pin-vs-migration|agility-slot|setup-provenance|quantum|longevity","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["primitives with no break-first analysis"]}
```

Severity: `Critical` = a primitive with no migration vehicle, or an
algorithm depended upon before its standard is final. `Important` =
pinned algorithm with no deprecation path, or opaque setup parameters
without reproducible provenance. `Minor`/`Note` = quantum and doc deltas.

## Rationalizations (from RED baseline 2026-12-06)

| Excuse | Reality |
|--------|---------|
| "The variant byte exists, so migration is handled" | A version byte with no code riding it is not a migration vehicle. |
| "Pinned algorithms are safe forever" | Legacy-verify-forever is a consensus pin; security demands replacement. The pin must have a break condition. |
| "HQC/FN-DSA slots are just documentation" | Reserved slots must be governance acts with test vectors and interop matrix runs, or they're meaningless. |
| "SLH-DSA is fine as a default" | SLH-DSA is non-CNSA, opt-in escape hatch only, with a fee premium. Making it a default is a prohibition violation. |

## Red Flags — STOP and verify

- A primitive has no migration vehicle (version byte exists but nothing rides it).
- HQC or FN-DSA is depended upon before FIPS 207/206 final.
- Key or signature sizes hard-coded as literals in consensus code.
- SLH-DSA usable as a default for any authority tier.
- No downgrade protection in a protocol negotiation.
- No pin-vs-migration map for a pinned algorithm.

**All of these mean: crypto-agility is NOT addressed. Produce the evidence or NO_GO.**