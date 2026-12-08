---
name: pqc-crypto-primitive-audit
description: >
  Use when auditing the fc PQ cryptographic module (WP-C1, Plan Tasks 0.2, 1.1): ML-DSA-87
  keygen/sign/verify with hedged signing, ML-KEM-1024 encaps/decaps,
  SLH-DSA-128s/256s (agility registry only), the SP 800-56C hybrid KEM
  combiner (HKDF-SHA-384), AES-256-GCM wrapper deprecating CBC+checksum,
  and Argon2id KDF wrapper. Triggers: reviewing fc/crypto/mldsa.hpp,
  mlkem.hpp, slhdsa.hpp, hybrid.hpp, and the value-type encodings
  (mldsa87_public_key, mldsa_signature, hybrid_signature).
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Crypto Primitive Audit (BTS-PQ-1-A3 Aligned)

## Overview

The fc PQ module is the cryptographic core of BTS-PQ-1. Every primitive
must pass NIST ACVP KAT vectors on all three backends (OpenSSL 3.5,
AWS-LC, liboqs), with dudect constant-time spot checks on native paths,
and interop fixtures exported to x/interop-matrix. The value types
(2592-byte ML-DSA-87 public keys, 4627-byte signatures, 1568-byte ML-KEM
encapsulation/ciphertext) must have FC_REFLECT, JSON, and base58
encodings with BTSMLD/BTSKEM prefixes and SHA-384-truncated checksums.

This skill aligns with **Spec Sections 4.1, 4.2, 4.8, 4.13** and **Plan Tasks 0.2, 1.1, 2.1, 3.7**.
It covers acceptance gates **AX-R0, AX-R2, AX-R7, AX-R21**.

## When to Use

- Auditing fc/crypto/mldsa.hpp + impl, mlkem.hpp, slhdsa.hpp, hybrid.hpp
- Reviewing value types mldsa87_public_key, mldsa_signature,
  slhdsa types, hybrid_signature with FC_REFLECT/JSON/base58
- Verifying ACVP KAT pass on OpenSSL, AWS-LC, liboqs backends
- Checking constant-time spot checks (dudect) on native signing paths
- Confirming interop fixtures exported for x/interop-matrix

Do NOT use for: protocol-layer variant types (pqc-protocol-variant-audit),
wallet KDF (pqc-wallet-v2-audit), or P2P handshake (pqc-p2p-transport-audit).

## Rules (no exceptions)

1. **ACVP KATs on all three backends.** ML-DSA-87, ML-KEM-1024, and
   SLH-DSA KATs pass on OpenSSL 3.5, AWS-LC, and liboqs. A backend that
   cannot reproduce a vector is a FAIL for that backend.

2. **Hedged signing by default.** ML-DSA signing uses hedged randomness
   (fresh randomizer per signature per FIPS 204); deterministic signing
   is never the default on consensus paths.

3. **Hybrid combiner is HKDF-SHA-384.** The SP 800-56C combiner concatenates
   classical and PQ shared secrets, binds context (both public keys and
   both ciphertexts), and outputs via HKDF-SHA-384. No XOR-only combiner.

4. **AES-256-GCM replaces CBC+checksum everywhere.** The CBC+SHA-256-checksum
   construction is deprecated; no new code path uses it.

5. **SLH-DSA is agility-only.** SLH-DSA-128s/256s are exposed only via the
   agility registry, never compiled into default consensus paths, never
   used for account keys (stateful LMS/XMSS restrictions apply).

6. **No hard-coded sizes.** Key and signature lengths derive from the
   variant registry; no magic constants 2592, 4627, 1568 in consensus code.

7. **Interop fixtures exported.** Golden vectors (keygen, sign, verify,
   encaps, decaps, combiner output) are written to build/fixtures/ for the
   x/interop-matrix CI job.

8. **Exact-size canonical codecs.** Every PQ type has `pack`/`unpack`/`pack_size`
   that reads/writes a fixed byte count with no length prefix. Variable
   types (SLH-DSA) read parameter-set byte first, then exact size implied.

9. **Dual verifier mandatory.** Every consensus verify calls two independent
   backends. Disagreement = error log + counter increment. Build flag
   `FC_PQ_REQUIRE_DUAL_VERIFIER` makes missing second backend a compile error.

## Checklist (every item, in order)

### Primitives

1. **ML-DSA-87 keygen/sign/verify.** FIPS 204 deterministic keygen from
   32-byte seed; hedged sign; verify. ACVP KATs pass on all three
   backends. Evidence: file:line of KAT registration per backend.
   **Plan Task 1.1**

2. **ML-KEM-1024 encaps/decaps.** FIPS 203 keygen from 64-byte seed;
   encapsulation produces 1568-byte ciphertext + 1568-byte encapsulation
   key; decaps recovers the shared secret. ACVP KATs pass on all three
   backends.
   **Plan Task 1.1**

3. **SLH-DSA-128s and SLH-DSA-256s.** Exposed via agility registry only;
   keygen/sign/verify compile and pass KATs behind a CMake flag; not in
   default consensus build.
   **Plan Task 1.1**

4. **Hybrid SP 800-56C combiner.** HKDF-SHA-384 over concatenated shared
   secrets with context binding both public keys and both ciphertexts.
   Wycheproof-style edge vectors pass.
   **Plan Tasks 1.1, 2.1, 3.2**

5. **AES-256-GCM wrapper.** Replaces CBC+checksum helpers; nonce handling
   documented; 16-byte tag verified.
   **Plan Task 1.1**

6. **Argon2id KDF wrapper.** Memory-hard parameters: at least 64 MiB
   (light tier), 256 MiB (high tier), t=3, p=1. No single-pass SHA KDF
   on any password path. Account-bound salt: `BTS-PQ-LIGHT/v1/<account>`
   or `BTS-PQ-HIGH/v1/<account>`. Entropy floor 80 bits for high tier.
   **Plan Task 3.7**

### Value Types and Encodings

7. **mldsa87_public_key (2592 B), mldsa_signature (4627 B).** FC_REFLECT,
   JSON, base58 with BTSMLD prefix and SHA-384-truncated checksum.
   **Plan Task 1.1**

8. **mlkem encapsulation key (BTSKEM prefix).** FC_REFLECT, JSON, base58
   with BTSKEM prefix and SHA-384-truncated checksum.
   **Plan Task 1.1**

9. **hybrid_signature (4692 B).** FC_REFLECT, JSON, base58; hybrid adds
   only 65 bytes over pure PQ on signatures. Layout: `[65-byte compact][4627-byte ML-DSA-87]`.
   **Plan Task 1.4**

10. **SLH-DSA types (32/64 B key).** FC_REFLECT, JSON, base58; agility
    registry gating verified at compile time.
    **Plan Task 1.1**

### Constant-Time, Dual Verifier, and Interop

11. **dudect spot checks.** Constant-time spot checks on native ML-DSA
    signing and ML-KEM encaps paths; 10^6 traces minimum.
    **Plan Task 0.2, 1.1**

12. **Dual verifier with disagreement telemetry.** Two backends compiled in;
    primary = vendored C, secondary = OpenSSL 3.5 or AWS-LC. Disagreement
    increments counter, logs at error level. `witness_node` refuses to
    produce blocks when `dual_verification_available()` is false.
    **Plan Task 2.1**

13. **Interop fixtures exported.** `build/fixtures/` contains golden vectors
    for every construction; file names match BSIP-138/BSIP-139 references.
    **Plan Task 1.7**

14. **Fuzz target.** libFuzzer entry point feeds arbitrary bytes to every
    `unpack` overload and hybrid decoder. Nightly 1M iterations under ASan+UBSan.
    Crash, timeout, or alloc > 1 MiB fails job.
    **Plan Task 1.1**

## Output

```json
{"skill":"pqc-crypto-primitive-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PQ-01","severity":"Critical|Important|Minor|Note","check":"mldsa87|mlkem1024|slhdsa|hybrid-combiner|aes-gcm|argon2id|value-types|constant-time|dual-verifier|interop-fixtures|fuzz","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["backends not tested","constructions not covered"]}
```

Severity: `Critical` = KAT failure on any backend, non-constant-time signing
path on consensus, SLH-DSA compiled into default consensus, hard-coded key
sizes, missing dual verifier. `Important` = missing interop fixtures, Argon2id
parameters below floor, hybrid combiner without context binding, fuzz target
missing. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- ACVP KATs pass on only one backend.
- ML-DSA signing defaults to deterministic (no hedged randomness).
- CBC+checksum still used in any new code path.
- SLH-DSA usable for account keys without agility registry gate.
- Key/sig sizes hard-coded as literals in consensus code.
- No dudect run on native signing paths.
- No dual verifier or missing disagreement telemetry.
- No interop fixtures in `build/fixtures/`.
- No libFuzzer target for PQ codecs.