---
name: pqc-interop-matrix
description: >
  Use when operating the cross-repo interop matrix (WP-X3): a CI job
  running shared vectors across OpenSSL, AWS-LC, liboqs, @noble/post-quantum,
  pyca/cryptography, and BouncyCastle implementations of every construction
  this spec defines (signature, KEM combiner, memo format, derivation,
  serialization). Any implementation drift blocks all ship gates. Triggers:
  reviewing build/fixtures/ golden vectors, the interop CI job, and drift
  reports.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Interop Matrix

## Overview

WP-X3 x/interop-matrix is the quality cross-repo track. A CI job runs
shared vectors across OpenSSL, AWS-LC, liboqs, @noble/post-quantum,
pyca/cryptography, and BouncyCastle implementations of every construction
this spec defines: ML-DSA-87 signature, ML-KEM-1024 KEM, the SP 800-56C
KEM combiner, the PQ memo format, brainkey derivation, and serialization.
The four implementations (core C++, bitshares-js, python-bitshares, plus
the reference backends) MUST produce identical derived keys from identical
brainkeys and identical serialized bytes for every operation carrying keys
or signatures. Any implementation drift blocks all ship gates.

## When to Use

- Reviewing build/fixtures/ golden vectors for every construction
- Operating the interop CI job across the six backends
- Investigating implementation drift between repos/backends
- Confirming drift blocks ship gates before release
- Verifying brainkey derivation identity across core/JS/Python

Do NOT use for: auditing a single repo's crypto (use the repo-specific
skills), or release signing (pqc-release-supply-chain).

## Rules (no exceptions)

1. **Six backends.** OpenSSL 3.5, AWS-LC, liboqs, @noble/post-quantum,
   pyca/cryptography, BouncyCastle. Every construction tested on every
   backend that implements it.
2. **Shared vectors.** One canonical fixture set in build/fixtures/;
   no repo maintains its own divergent vectors.
3. **Identical outputs.** ML-DSA-87 signatures, ML-KEM-1024
   ciphertexts/encapsulation keys, hybrid combiner outputs, derived brainkey
   keys, and serialized bytes must be identical across implementations
   given identical inputs.
4. **Drift blocks ship gates.** Any interop failure blocks WP-J5, WP-P4,
   WP-C7, and all other ship gates until resolved.
5. **Fixture naming.** File names match BSIP-138 / BSIP-139 references so
   the spec and fixtures stay aligned.

## Checklist (every item, in order)

1. **Fixture canon established.** build/fixtures/ contains golden vectors
   for: ML-DSA-87 keygen/sign/verify, ML-KEM-1024 keygen/encaps/decaps,
   SP 800-56C hybrid combiner, PQ memo format (S-5), brainkey PQ
   derivation (Section 3.3), and serialization for variant key/signature
   types.
2. **CI job runs all six backends.** The interop job exercises each
   construction on each backend that implements it; results published per
   run.
3. **Core C++ (fc) matches.** OpenSSL 3.5 / AWS-LC / liboqs backend outputs
   match fixtures.
4. **bitshares-js matches.** @noble/post-quantum and WASM liboqs outputs
   match fixtures.
5. **python-bitshares matches.** pyca/cryptography outputs match fixtures.
6. **BouncyCastle reference.** Java reference implementation matches
   fixtures (independent cross-check).
7. **Brainkey derivation identity.** All four implementations produce
   identical derived keys from identical brainkeys (verified by the
   x/interop-matrix CI job).
8. **Serialization identity.** All four implementations produce identical
   serialized bytes for every operation carrying keys or signatures.
9. **Drift response.** On any mismatch, the failing implementation is
   fixed before any ship gate proceeds; no workaround or "close enough"
   acceptance.
10. **Fixture drift from spec.** If BSIP-138/BSIP-139 change, fixtures are
    regenerated and the interop job re-run before any dependent work.

## Output

```json
{"skill":"pqc-interop-matrix","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","tip":"<commit>",
 "findings":[{"id":"IM-01","severity":"Critical|Important|Minor|Note","check":"fixture-canon|ci-six-backends|core-match|js-match|py-match|bouncycastle-match|brainkey-identity|serialization-identity|drift-blocks-gates|spec-fixture-alignment","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["backends not in matrix"]}
```

Severity: `Critical` = any implementation drift on a consensus-critical
construction, ship gate passed despite interop failure, fixtures divergent
from spec. `Important` = a backend missing from the matrix, CI job not
running all constructions, brainkey derivation mismatch between two
clients. `Minor`/`Note` = fixture naming/doc deltas.

## Red Flags — STOP and verify

- Ship gate passed with an open interop mismatch.
- build/fixtures/ missing any construction from the list above.
- CI job not run on all six backends.
- Brainkey derivation differs between core and JS or Python.
- Serialized bytes differ between implementations for the same operation.