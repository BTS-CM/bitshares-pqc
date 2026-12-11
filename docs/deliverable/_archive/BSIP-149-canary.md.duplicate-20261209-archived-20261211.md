# BSIP-149: ECDSA Canary for PQ Emergency Sunset

**Status:** Draft  
**Type:** Governance  
**Author:** BTS-PQ-1 Program  
**Created:** 2026-12-09  
**Supersedes:** None

## Abstract

This BSIP defines a public, reproducible ECDSA canary that provides cryptographic evidence that secp256k1 classical signatures are broken. When the canary fails verification, governance may set the one-way `pq_emergency_sunset` flag to disable legacy-only signature paths on the BitShares blockchain.

## Motivation

A classical-signature emergency sunset must not look like a governance whim. The canary provides reproducible, public evidence: anyone can recompute the expected signature from the published seed and confirm whether secp256k1 verification still holds. If verification fails, the classical curve is cryptographically compromised and the emergency sunset path is justified.

## Canary Data

All values below are public by design. The private key is published so that any independent party can reproduce the expected signature and verify it against the published public key.

### Published Seed

```
seed_hex: 756d0298b929630c940450cf9f1ce03c39bdc3f64fd57fcd6ef8e2fab9ae29c0
```

### Message Signed

The message is the ASCII string `BTS-PQ-CANARY/v1:` followed by the seed hex:

```
BTS-PQ-CANARY/v1:756d0298b929630c940450cf9f1ce03c39bdc3f64fd57fcd6ef8e2fab9ae29c0
```

### Expected ECDSA Signature (secp256k1, SHA-256, DER-encoded)

```
signature_hex: 3046022100990c98b64534316ef9c472af76edefca5b76f9baef53d86b153443831ac86957022100c57907696f55eb2b4e9ed737057c22f43bd0ee447888e3fdb2664f637cc3739f
```

### Verification Public Key (uncompressed, X9.62)

```
public_key_hex: 042a5292057464b6274bff33a3dec54f70cbf2cb7427a9efd05871ed21a3b50161eab293160c39285117400116001fe0bd66022b79091283dacaef984278409b5b
```

### Signing Private Key (published for independent reproduction)

```
-----BEGIN PRIVATE KEY-----
MIGEAgEAMBAGByqGSM49AgEGBSuBBAAKBG0wawIBAQQgE9j7BMcZNuOVv5f3PThA
herJUpEKodUrhAzXqgIDoHyhRANCAAQqUpIFdGS2J0v/M6PexU9wy/LLdCep79BY
ce0ho7UBYeqykxYMOShRF0ABFgAf4L1mAit5CRKD2srvmEJ4QJtb
-----END PRIVATE KEY-----
```

## Verification Procedure

Any independent party can verify the canary:

1. Compute `message = "BTS-PQ-CANARY/v1:" || seed_hex`
2. Compute `digest = SHA-256(message)`
3. Verify `ECDSA_verify(public_key, digest, signature)` using secp256k1
4. If verification fails, secp256k1 is cryptographically compromised

## Emergency Sunset Trigger

When the canary verification fails (i.e., the published signature no longer verifies under secp256k1), the `pq_emergency_sunset` chain parameter may be set to `true`. This is a one-way latch:

- Once set to `true`, it cannot be cleared
- When `true`, legacy-only signature authorities are rejected after the hard fork time
- At least one PQ signature scheme must remain enabled (see `disabled_pq_schemes` validation)

## Security Considerations

- The canary private key is published intentionally. Anyone can reproduce the expected signature.
- The canary does not protect against quantum attacks on ML-DSA-87 or ML-KEM-1024.
- The canary is evidence, not a trigger. Governance must still vote to set `pq_emergency_sunset`.
- The canary seed must never be reused for any other purpose.

## References

- [FIPS 186-5] Digital Signature Standard (DSS), including ECDSA
- [SEC 2] Recommended Elliptic Curve Domain Parameters, secp256k1
- [BSIP-141] Confidential Operations Deprecation
- [BSIP-144] Legacy Sunset

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Task 3.5: ECDSA Canary and Emergency Sunset Flag).

### Implementation status: IMPLEMENTED

### Code locations

- `chain_parameters::ext` — `pq_emergency_sunset` one-way latch
- `committee_member_evaluator.cpp` — one-way latch validation on `pq_emergency_sunset`
- `tooling/pq_canary.py` — canary verification from published seed

