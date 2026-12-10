# GPG Key Rotation and Transition Plan (WP-C7 Item 9)

## Overview

This document describes the GPG key rotation and transition procedure for
BitShares release signing. As part of the BTS-PQ-1 hard fork migration, the
project transitions from legacy GPG-only release signing to a dual-signature
scheme combining classical (LMS/RFC 8554) and post-quantum (ML-DSA-87/FIPS 204)
signatures.

## Current State

- Release artifacts are signed with a single GPG key
- GPG key fingerprint: documented in RELEASE.md
- Key is stored on a YubiKey HSM with backup in an air-gapped safe

## Target State

- Release artifacts carry dual signatures: LMS + ML-DSA-87
- GPG signature retained for backward compatibility during transition
- LMS key managed with state tracking (RFC 8554 stateful signatures)
- ML-DSA-87 key generated from FIPS 204 compliant source

## Transition Timeline

### Phase 1: Pre-fork (immediate)
- Generate ML-DSA-87 key pair (via liboqs-python or AWS-LC)
- Generate LMS key pair (via liboqs-lms or reference implementation)
- Publish ML-DSA-87 and LMS public keys alongside GPG public key
- Update release_sign.py to emit dual signatures (placeholders until backends available)

### Phase 2: Fork activation (HARDFORK_BTS_PQ_1_TIME)
- Release artifacts signed with: GPG + LMS + ML-DSA-87
- All three signatures included in .dual.json
- Verifiers must check at least two of three signatures

### Phase 3: Post-transition (legacy sunset T)
- GPG signature retired
- Release artifacts signed with: LMS + ML-DSA-87 only
- Verifiers check both signatures

## Key Management

### LMS Key State

LMS is stateful: each private key instance signs a bounded number of messages
(2^32 for LMS with default parameters). The signing state tracks the next
unused private key index and must be persisted between signings.

- State file: `release_signatures/lms-state.json`
- On each sign: increment index, persist state, sign
- On state exhaustion: generate new LMS key pair, rotate public key

### ML-DSA-87 Key

ML-DSA-87 uses hedged signing (FIPS 204 §5.2.3): the signing nonce is derived
as SHA-384(secret_key || message || OS nonce), eliminating the need for per-message
randomness and making the key stateless.

- No state tracking required
- Key can be used until cryptanalytic advances necessitate rotation

### GPG Key Rotation

The legacy GPG key follows the existing rotation procedure:
1. Generate new GPG subkey
2. Cross-sign old and new keys
3. Publish new public key to key servers
4. After grace period, retire old subkey

## Verification

A verifier script (`tooling/release_sign.py --verify`) checks:
1. Artifact SHA-256 and SHA-384 digests match .dual.json
2. LMS signature verifies (or is placeholder)
3. ML-DSA-87 signature verifies (or is placeholder)
4. At least two of three (GPG, LMS, ML-DSA-87) signatures valid during transition

## Rollback

If dual-signature verification fails:
1. Rebuild artifact from clean source
2. Re-sign with fresh keys
3. Investigate key compromise if signatures fail on known-good artifacts

## References

- RFC 8554: Leighton-Micali Signatures (LMS)
- FIPS 204: Module-Lattice-Based Digital Signature Standard (ML-DSA)
- FIPS 205: Stateless Hash-Based Digital Signatures (SLH-DSA, agility registry only)
- SP 800-56C: Recommendation for Key-Derivation Methods in Key-Establishment Schemes
