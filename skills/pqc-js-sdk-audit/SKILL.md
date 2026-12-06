---
name: pqc-js-sdk-audit
description: >
  Use when auditing the bitshares-js PQ path (WP-J0..J5, fork
  bitshares/pqc): revival/modernization (Node 20/22 CI, @noble/secp256k1
  replacing ecurve/bigi), variant serialization mirroring S-1/S-2 with
  varbytes, base58 BTSMLD/BTSKEM prefixes + SHA-384-truncated checksums,
  TransactionBuilder PQ paths and account_migrate_pq, @noble/post-quantum
  integration (verification-tier per Section 7.3 policy), WASM liboqs
  signing backend, hybrid memo encode/decode (S-5), PQ1 interim format,
  brainkey PQ derivation, wallet v2 (AES-256-GCM + Argon2id over
  IndexedDB), registry client, @bitshares/pqc-ui-kit, and the 3.x-PQ ship
  gate (independent audit as release gate). Triggers: reviewing lib/
  chain/ecc/serialization/memo, package.json, and the JS fork branches.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC JS SDK Audit

## Overview

bitshares-js is dormant (last meaningful commit January 2022) and uses
ecurve/bigi pure JavaScript (not constant-time), bs58, crypto-js AES-CBC.
WP-J0 revives it before features. The JS PQ path must mirror core's variant
types byte-for-byte (AX-J1: byte-identical serialization to core fixtures
for 100% of cases). Per Section 7.3 policy, @noble/post-quantum is
acceptable for signature VERIFICATION and low-value hot wallets with a
displayed caveat; high-value browser signing MUST use a WASM build of
liboqs (or AWS-LC via WASM) or delegate to a native companion. An
independent audit (Cure53, NCC Group, or Trail of Bits class) of the JS PQ
path is a release gate for bitshares-js 3.x stable.

## When to Use

- Auditing WP-J0 revival: CI on Node 20/22, dependency audit/pinning,
  ecurve/bigi -> @noble/secp256k1, npm provenance, TypeScript surface
- Reviewing WP-J1 variant serialization + base58 BTSMLD/BTSKEM prefixes
- Auditing WP-J2 @noble/post-quantum integration + WASM liboqs backend +
  hybrid memo + PQ1 + brainkey derivation
- Checking WP-J3 registry client + wallet v2 (IndexedDB, Argon2id)
- Reviewing WP-J4 ws-tls + @bitshares/pqc-ui-kit
- Verifying WP-J5 3.x-PQ ship gate: audit complete, provenance, interop
  matrix green

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), core
protocol variants (pqc-protocol-variant-audit), python SDK
(pqc-python-sdk-audit), or wallet v2 crypto design
(pqc-wallet-v2-audit covers the shared spec; this skill audits the JS
implementation).

## Rules (no exceptions)

1. **Revival before features.** WP-J0 must land with full existing test
   suite green on the modernized stack; bundle-size budget enforced in CI.
2. **Byte-identical serialization to core.** AX-J1: 100% of cases match
   core-generated golden fixtures; varbytes serialization for variant
   types.
3. **New base58 prefixes.** BTSMLD for ML-DSA keys, BTSKEM for ML-KEM
   encapsulation keys, SHA-384-truncated checksums replacing RIPEMD-160.
4. **JS PQ path policy.** @noble/post-quantum for verification-tier usage
   and low-value hot wallets only; high-value browser signing requires
   WASM liboqs / AWS-LC-WASM or native delegation; policy blocks noble on
   high-value tiers unless explicitly overridden.
5. **Independent audit as release gate.** bitshares-js 3.x stable ships only
   after an independent audit of the JS PQ path; findings resolved or
   formally accepted.
6. **npm provenance attestations.** Packages ship provenance; 3.x-PQ
   changelog is semver-major.
7. **Interop matrix green.** PQ memo round-trips with Python; KATs pass;
   any implementation drift blocks ship gates (WP-X3).

## Checklist (every item, in order)

### WP-J0 js/pq0-modernize (P0-Blocking, weeks 1-2)

1. **CI on Node 20/22.** Lint and test gates pass; modern toolchain.
2. **Dependency audit and pinning.** Dead deps removed; lockfile committed.
3. **ecurve/bigi -> @noble/secp256k1.** Constant-time, maintained replacement
   for legacy paths.
4. **npm provenance setup.** Provenance attestations configured.
5. **TypeScript type surface.** Public API typed; strict mode where feasible.
6. **AX-J0.** Full existing test suite green on modernized stack; bundle-size
   budget enforced.

### WP-J1 js/pq1-serialize (P0-Blocking, weeks 3-4)

7. **Variant key/signature types.** Mirror S-1/S-2 with varbytes
   serialization; FC_REFlect-equivalent in JS.
8. **Base58 encoders.** BTSMLD / BTSKEM prefixes; SHA-384-truncated
   checksums.
9. **TransactionBuilder paths.** Variant signatures and account_migrate_pq
   operation construction.
10. **Golden fixture tests.** Against core-generated vectors.
11. **AX-J1.** Byte-identical serialization to core fixtures for 100% of
    cases.

### WP-J2 js/pq2-crypto (P0-Blocking, weeks 4-6)

12. **@noble/post-quantum integration.** ML-DSA-87 verify and ML-KEM-1024
    encaps; verification-tier usage per Section 7.3 policy.
13. **WASM liboqs signing backend.** Fallback policy wiring; high-value
    signing routed to WASM/native.
14. **Hybrid memo encode/decode.** Per S-5; HKDF-SHA-384 combiner with
    context binding.
15. **PQ1 interim format.** Magic prefix + versioned payload inside
    memo.message.
16. **Brainkey PQ derivation.** HKDF-SHA-384(brainkey, BTS-PQ-v1 ||
    account_index || role) per Section 3.3 / BSIP-138.
17. **AX-J2.** KATs pass; PQ memo round-trips with Python implementation;
    signing-path policy blocks noble on high-value tiers unless overridden.

### WP-J3 js/pq3-registry-client (P0-Parallel, weeks 4-6)

18. **Registry read/write.** Against WP-C8 API; account -> PQ memo key +
    fingerprint resolution.
19. **Fingerprint display.** Out-of-band verification UI.
20. **Wallet v2.** AES-256-GCM + Argon2id over IndexedDB; legacy v1 import.
21. **AX-J3.** Registry round-trip on testnet; wallet v2 upgrade path from
    v1 fixtures; Argon2id parameters enforce documented floor (64 MiB, t=3,
    p=1, ~0.5 s).

### WP-J4 js/pq4-ws-tls and pqc-ui-kit (P1, weeks 6-8)

22. **bitsharesjs-ws.** Tolerates/requires RFC 10024 groups; PQ node feature
    negotiation; exposes negotiated TLS group and node PQ features.
23. **@bitshares/pqc-ui-kit.** Headless React/Preact components: key-type
    badges, migration wizard flow, PQ memo composer, fee estimator, sunset
    countdown.
24. **Component tests.** Render against fixture API responses.
25. **AX-J4.** ui-kit components render; ws library connects to RFC 10024
    endpoint.

### WP-J5 js/release/3.x-PQ (ship gate)

26. **All WP-J0..J4 merged.** Independent audit complete (Section 7.3 gate);
    provenance attestations; migration guide; semver-major changelog.
27. **AX-J5.** Independent audit findings resolved or formally accepted;
    interop matrix green.

## Output

```json
{"skill":"pqc-js-sdk-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"JS-01","severity":"Critical|Important|Minor|Note","check":"revival-ci|byte-identical-serialization|base58-prefixes|js-pq-policy|wasm-liboqs|independent-audit|npm-provenance|interop-matrix|wallet-v2|pq1-format|brainkey-derivation","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["packages not tested"]}
```

Severity: `Critical` = serialization not byte-identical to core fixtures,
high-value signing via @noble/post-quantum without WASM/native or audit,
no independent audit before 3.x stable, wallet v2 without Argon2id,
PQ memo round-trip with Python fails. `Important` = CI not on Node 20/22,
bundle-size budget missing, npm provenance not configured, ui-kit
components untested. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- @noble/post-quantum used for high-value browser signing without WASM
  liboqs or native delegation and without an audit.
- Serialization differs from core golden fixtures on any case.
- No independent audit of the JS PQ path before 3.x-PQ ship gate.
- Wallet v2 KDF below Argon2id floor (64 MiB, t=3, p=1).
- JS and Python cannot round-trip a PQ memo.