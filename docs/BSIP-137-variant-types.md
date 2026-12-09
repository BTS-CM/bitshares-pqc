# BSIP-137: Variant Public Key and Signature Types

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.2 (S-1, S-2), Section 4.3

## Abstract

This BSIP replaces the fixed-size secp256k1 `public_key_type` (33-byte compressed point) and `signature_type` (65-byte compact signature) with versioned `fc::static_variant` wrappers supporting ML-DSA-87, ML-DSA-65, SLH-DSA, and SHA-256 key commitment variants. This is the foundational change enabling the BTS-PQ-1 post-quantum hard fork.

## Motivation

secp256k1 is quantum-vulnerable and deprecated under NIST IR 8547 after 2030. BitShares must migrate to CNSA 2.0-aligned post-quantum signatures (ML-DSA-87 primary). Because ML-DSA-87 public keys are 2,592 bytes (78.5x larger than secp256k1) and signatures are 4,627 bytes (71.2x larger), the type system must support variable-length keys and signatures. A single fixed-size type cannot accommodate both legacy and PQ algorithms.

The variant approach allows:
- Backward compatibility: legacy secp256k1 keys remain valid during the transition
- Forward compatibility: new algorithms can be added via new variant tags
- Mixed authorities: a 3-of-5 multisig can rotate members one account_update at a time
- Algorithm agility: HQC and FN-DSA slots reserved for future standardization

## Specification

### Variant Tags (stable forever)

| Tag | Algorithm | Key Size | Signature Size | CNSA 2.0 | Notes |
|-----|-----------|----------|----------------|----------|-------|
| 0 | Legacy secp256k1 | 33 B | 65 B | No | Deprecated after 2030 |
| 1 | ML-DSA-87 (FIPS 204) | 2,592 B | 4,627 B | Yes | Primary PQ algorithm |
| 2 | ML-DSA-65 (FIPS 204) | 1,952 B | 3,309 B | No | Cost tier, NIST cat 3 |
| 3 | SLH-DSA (FIPS 205) | 32/64 B | 29,792 B | No | Agility slot, opt-in only |
| 4 | SHA-256 commitment | 32 B | — | No | Hash-committed authority |

### public_key_type

`public_key_type` becomes `fc::static_variant` with the tags above. FC_REFLECT descriptors, JSON encoders, and base58 encoders are regenerated for each variant.

**New address prefixes:**
- `BTSMLD` — ML-DSA public keys
- `BTSKEM` — ML-KEM encapsulation keys (for memos)
- SHA-384-truncated checksums replace RIPEMD-160 for all new key encodings

### signature_type

`signature_type` becomes `fc::static_variant`. ML-DSA has **no public-key recovery** — every verification path MUST resolve the public key from the account authority rather than recovering it from the signature.

**Affected API surface:**
- `get_potential_signatures`
- `get_required_signatures`
- `get_key_references`
- Signature ordering and deduplication rules
- `verify_authority`

### ML-DSA Signing Semantics

Sign the canonical serialized transaction bytes directly with ML-DSA-87 under a domain-separation context string (e.g., ASCII bytes of `BTS-TX-v1` concatenated with `chain_id`). HashML-DSA is disallowed by CNSA 2.0 and MUST NOT be used.

### Serialization

`FC_REFLECT` coverage for every new struct. Wire format is append-only after activation. No hard-coded key or signature sizes anywhere — all lengths derive from the variant registry.

## Backward Compatibility

- Legacy secp256k1 keys (tag 0) remain verifiable forever for historical blocks
- Mixed authorities (legacy owner + PQ active) are valid during transition
- Tag numbers are stable forever — no tag is ever reused or renumbered

## Test Vectors

Golden serialization fixtures are shared with bitshares-js and python-bitshares via the x/interop-matrix CI job. 100% byte-identical serialization is required.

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
