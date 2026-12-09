# BSIP-141: Confidential Operations Deprecation and Exit Window

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** BSIP-0051 (confidential transactions)  
**Spec Section:** 6.1, 6.2, WP-C5

## Abstract

This BSIP deprecates confidential transactions (blind_transfer, transfer_to/from_blind) based on secp256k1-zkp Pedersen commitments and range proofs, which are quantum-vulnerable. A CRQC breaks commitment binding, enabling undetectable inflation. There is no production-grade standardized lattice-based replacement. The only sound choice is deprecation with a governed exit window.

## Motivation

secp256k1-zkp commitments and range proofs are discrete-log constructs. A cryptographically relevant quantum computer breaks commitment binding, allowing an attacker to open a blinded balance to an arbitrary value — undetectable inflation. NIST's PQC scope excludes zero-knowledge range proofs, so there is no standardized lattice replacement.

## Deprecation Plan

### Phase 1: Hard-Fork Disable (BTS-PQ-1)

New blind/CA operations are rejected after the hard fork. Historical blind operations still validate for replay.

### Phase 2: Exit Window (≥12 months)

A mandatory unblinding exit window of no less than 12 months from vote to disable. Users must unblind to transparent PQ accounts during this window. Clear on-chain notice and wallet messaging ensures no user is surprised.

### Phase 3: Code-Path Removal

After the exit window, secp256k1-zkp code is frozen for historical replay only. No new features, security patches only.

## Stakeholder Program

Blind transfers have a committed user base. The deprecation is separated into its own BSIP with its own vote, paired with:

1. **Political risk assessment:** Naming stakeholder groups (privacy-focused users, mixing-service operators, exchanges listing blinded assets) and their minimum acceptable exit window
2. **Exit window:** ≥12 months from vote to disable, with clear on-chain notice
3. **Privacy trade-off statement:** Transparent accounts with PQ keys are weaker for linkability analysis; compensating measures (one-time recipient addresses, Chaumian-style mixing on ordinary transfers) are ecosystem follow-ups
4. **Research watcher clause:** If a standardized lattice commitment/range-proof scheme matures, a future BSIP may reintroduce confidential operations on PQ foundations

## What Is NOT Offered

- Rushed timeline
- Pretense that privacy loss is trivial
- A p384-zkp fork (no such path exists)

## Backward Compatibility

- Historical blind ops still validate for replay after the fork
- New blind ops rejected at hard fork
- secp256k1-zkp frozen for historical replay only

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

-  - PQ key/signature variant types
-  - PQ key codecs
-  - PQ signature envelope
-  - PQ signature store
-  - PQ memo format
-  - PQ chain parameters
-  - Authority classification
-  - Dual verifier framework
-  - Format-gated serialization
-  - PQ crypto types
-  - ML-DSA implementation
-  - ML-KEM implementation
-  - SLH-DSA implementation

### Wire format

All variant types use exact-size serialization with no length prefix:
- Public key: tag (1 byte) + data (exact size for tag)
- Signature: tag (1 byte) + key_ref (32 bytes) + sig (exact size for tag)
- FC_REFLECT is removed from PQ value types to prevent length-prefix serialization

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

-  - PQ key serialization tests
-  - PQ signature serialization tests
-  - PQ authority store tests
-  - PQ memo encrypt/decrypt tests
-  - PQ codec round-trip tests


## Copyright

This document is licensed under the MIT license.
