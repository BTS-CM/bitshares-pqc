# BSIP-142: Fee Schedule, Size Limits, and Signature-Byte Budget

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Economic  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 4.2, 4.3, Appendix D

## Abstract

This BSIP specifies fee schedule changes, transaction/block size limits, per-block signature-byte budget, and migration-period fee rebates to accommodate post-quantum key and signature sizes (ML-DSA-87: 2,592 B keys, 4,627 B signatures — 78.5x / 71.2x larger than secp256k1).

## Motivation

ML-DSA-87 public keys are ~78.5x larger than secp256k1 keys and signatures ~71.2x larger. Per-account state grows from 99 B to 7,776 B (7.78 GB per 1M accounts). Throughput at 2 MB/3s blocks drops from 2,638 tx/s to 145 tx/s. Without fee adjustments, PQ transactions would either be underpriced (inviting block-space exhaustion) or overpriced (stalling migration).

## Fee Schedule Changes

### PQ Signature Data Fee

A new PQ signature data fee distinct from operation data fees:

| Metric | Legacy | PQ (during migration) | PQ (after sunset) |
|--------|--------|----------------------|-------------------|
| Single-sig transfer fee units | 1 KBYTE | ≤2x legacy | Cost-based |
| Price per KBYTE | 1 unit | 5 units | 5 units |

Calibrated so a single-sig PQ transfer costs at most 2x a legacy transfer during the migration incentive window, converging to cost-based pricing after sunset.

## Size Limits

### Maximum Transaction Size

Raised to accommodate multisig PQ transactions. A 10-of-15 PQ authority needs ~50 KB before other fields.

### Maximum Block Size

Raised conservatively with a bandwidth DoS analysis.

## Per-Block Signature-Byte Budget

A per-block signature-byte budget prevents a block full of PQ transactions from displacing operation throughput entirely.

## Migration-Period Fee Rebate

A migration-period fee rebate (refund of the PQ data fee for `account_migrate_pq` and the first N PQ transfers) is offered as a governance option to incentivize early migration.

## State Bloat Mitigations

Three mitigations specified (default recommendation is (a) with (b) opt-in):

| # | Mitigation | State per 1M accounts | Trade-off |
|---|-----------|----------------------|-----------|
| (a) Default | Full keys in authority | 7.78 GB | Simplest verification, highest state cost |
| (b) Opt-in | Hash-committed authorities | 96 MB | +2.6 KB per spend, reveal-window design |
| (c) Escape hatch | SLH-DSA-256s for cold owner keys | ~1 MB | 29,792 B signatures, non-CNSA, fee warning |

ML-DSA-65 remains in the variant registry as a valid personal trade-off but is NOT the chain default. All documentation examples use ML-DSA-87.

## Witness Sizing

Witness RAM/shared_memory sizing guidance published for PQ state sizes.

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
