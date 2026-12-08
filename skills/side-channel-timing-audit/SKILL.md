---
name: side-channel-timing-audit
description: >
  Use when auditing constant-time PQ paths (Plan Tasks 0.2, 1.1, 3.2):
  dudect/ctgrind spot checks on native ML-DSA signing, ML-KEM encaps,
  ECDH, and the hybrid combiner. Triggers: reviewing fc/crypto/elliptic_secp256k1.cpp,
  fc/crypto/mldsa.cpp, fc/crypto/mlkem.cpp, fc/crypto/hybrid.cpp.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Side-Channel Timing Audit (BTS-PQ-1-A3 Aligned)

## Overview

Every consensus cryptographic path must be constant-time. Variable-time
operations leak private keys to timing attackers. This skill audits:
legacy ECDH (D11), ML-DSA-87 signing, ML-KEM-1024 encapsulation, and
the hybrid SP 800-56C combiner.

This skill aligns with **Spec Sections 4.1, 4.13** and **Plan Tasks 0.2, 1.1, 3.2**.
It covers acceptance gates **AX-R0, AX-R2, AX-R19**.

## When to Use

- Running dudect/ctgrind on get_shared_secret (ECDH)
- Running dudect/ctgrind on ML-DSA-87 sign
- Running dudect/ctgrind on ML-KEM-1024 encaps
- Checking hybrid combiner has no secret-dependent branches

Do NOT use for: functional correctness (pqc-crypto-primitive-audit),
protocol variant types (pqc-protocol-variant-audit).

## Rules (no exceptions)

1. **ECDH constant-time.** `get_shared_secret` uses secp256k1 ecmult with
   fixed window, not `secp256k1_ec_pubkey_tweak_mul`. Output matches
   legacy SHA-512(x-coordinate) exactly.

2. **ML-DSA signing constant-time.** Native signing path (not OpenSSL
   backend) has no secret-dependent branches, no secret-dependent memory
   access. dudect 10^6 traces minimum.

3. **ML-KEM encaps constant-time.** Native encapsulation path has no
   secret-dependent branches. dudect 10^6 traces minimum.

4. **Hybrid combiner constant-time.** HKDF-SHA-384 over concatenated
   secrets; no secret-dependent branches in context binding.

5. **Nightly only.** Timing tests marked `manual` and run nightly on
   fixed runner. Not on every PR (noise makes them flaky).

6. **ASan+UBSan on fuzz.** libFuzzer target for PQ codecs runs 1M
   iterations under ASan+UBSan. Crash, timeout, or alloc > 1 MiB fails.

## Checklist (every item, in order)

### Legacy ECDH

1. **ecdh_ct_matches_legacy_vectors.** 8 fixed vectors + 500 random
   pairs produce byte-identical SHA-512(x-coordinate) output. Test:
   ecdh_ct_test.cpp passes.
   **Plan Task 0.2**

2. **ecdh_timing_constant.** dudect/ctgrind on get_shared_secret with
   10,000+ samples. No statistically significant timing difference.
   Test marked manual, runs nightly.
   **Plan Task 0.2**

### PQ Primitives

3. **ML-DSA signing dudect.** Native signing path (not OpenSSL backend)
   dudect 10^6 traces. Evidence: build/fixtures/dudect_mldsa_sign.log.
   **Plan Task 1.1**

4. **ML-KEM encaps dudect.** Native encapsulation path dudect 10^6
   traces. Evidence: build/fixtures/dudect_mlkem_encaps.log.
   **Plan Task 1.1**

5. **Hybrid combiner dudect.** HKDF-SHA-384 context binding dudect
   10^6 traces. Evidence: build/fixtures/dudect_hybrid_combiner.log.
   **Plan Task 1.1**

### Fuzzing

6. **PQ codec fuzz target.** libFuzzer entry point feeds arbitrary
   bytes to every unpack overload and hybrid decoder. Nightly 1M
   iterations under ASan+UBSan. Crash/timeout/alloc > 1 MiB = FAIL.
   Evidence: pq_codec_fuzz.cpp.
   **Plan Task 1.1**

## Output

```json
{"skill":"side-channel-timing-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"SC-01","severity":"Critical|Important|Minor|Note","check":"ecdh-ct|mldsa-sign-ct|mlkem-encaps-ct|hybrid-combiner-ct|fuzz-target|nightly-run","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not timed"]}
```

Severity: `Critical` = variable-time ECDH, ML-DSA signing, or ML-KEM
encaps on consensus path; fuzz target missing; no dudect run. `Important`
= nightly run not configured, ASan/UBSan not on fuzz. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- get_shared_secret uses secp256k1_ec_pubkey_tweak_mul (variable-time).
- ML-DSA native signing has secret-dependent branches.
- ML-KEM native encaps has secret-dependent branches.
- Hybrid combiner has secret-dependent branches in context binding.
- No libFuzzer target for PQ codecs.
- Timing tests run on every PR (flaky) instead of nightly.
- No dudect/ctgrind evidence artifacts.