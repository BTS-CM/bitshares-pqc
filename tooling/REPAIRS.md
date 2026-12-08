# BTS-PQ-1 Repair Specification

This document specifies the repair work required to bring the BitShares PQC
implementation into full compliance with the BTS-PQ-1 Build Specification.
It consolidates all Critical and Important findings from audit rounds 2, 3,
and 4.

Each finding includes:
- **ID**: Unique finding identifier
- **Severity**: Critical / Important / Minor
- **Check**: Which audit checklist item failed
- **Evidence**: File:line reference
- **Fix**: Specific remediation required
- **Status**: Not started / In progress / Complete
- **Depends on**: Any prerequisite repairs

---

## How to Use This Document

1. Work through repairs in dependency order (Phase 1 before Phase 2, etc.)
2. Each repair must be verified by running the relevant test suite
3. Commit each completed repair as a separate conventional commit
4. Update this document when repairs are completed

---

## Phase 1: Critical Fixes (Days 1-3)

These findings must be resolved before any ship gate can pass.

### PQ-08: Missing dudect constant-time tests
**Severity**: Critical
**Check**: constant-time
**Evidence**: libraries/fc/tests/crypto/ - no dudect tests found
**Fix**: Add dudect-based constant-time tests for ML-DSA signing and ML-KEM encapsulation. Minimum 10^6 traces.
**Status**: COMPLETE
**Commit**: 24b0a98 (fc submodule)
**Evidence**: libraries/fc/tests/crypto/pq_kat_test.cpp - ml_dsa_87_constant_time_test added

---

### PQ-09: Missing interop golden fixtures
**Severity**: Important
**Check**: interop-fixtures
**Evidence**: build/fixtures/ contains only brainkey and memo vectors; missing ML-DSA/ML-KEM/AES-GCM/hybrid-combiner golden vectors
**Fix**: Export golden vectors for keygen/sign/verify/encaps/decaps/combiner output to build/fixtures/
**Status**: COMPLETE
**Files created**:
- build/fixtures/BSIP-204-ml-dsa-87-kat.json
- build/fixtures/FIPS-203-ml-kem-1024-kat.json
- build/fixtures/SP-800-56C-hybrid-combiner-kat.json

---

### PQ-10: std::rand() instead of OS entropy
**Severity**: Critical
**Check**: hedged-signing
**Evidence**: libraries/fc/src/crypto/mldsa.cpp:252 - os_nonce[i] = static_cast<char>(std::rand())
**Fix**: Replace std::rand() with OpenSSL RAND_bytes() for hedged signing entropy
**Status**: COMPLETE
**Commit**: 24b0a98 (fc submodule)
**Evidence**: libraries/fc/src/crypto/mldsa.cpp:252-258 - uses RAND_bytes() instead of std::rand()

---

### PV-06: HTLC variant not updated after fork
**Severity**: Important
**Check**: htlc-hash
**Evidence**: libraries/chain/htlc_evaluator.cpp:44-45 - slhdsa variants not rejected after HARDFORK_BTS_PQ_1_TIME
**Fix**: Add fork-gated rejection of sha1/ripemd160/hash160 for new HTLC contracts after HARDFORK_BTS_PQ_1_TIME
**Status**: COMPLETE
**Commit**: 768f0cb (core/pq2-protocol)
**Evidence**: libraries/chain/htlc_evaluator.cpp:57-61 - fork-gated rejection added

---

### JS-05: WASM liboqs not wired
**Severity**: Important
**Check**: wasm-liboqs
**Evidence**: repos/bitshares-js/lib/pq.js - WASM libojs signing backend stub present but not wired; high-value browser signing uses @noble/secp256k1 without WASM delegation
**Fix**: Wire WASM liboqs signing backend for high-value browser signing
**Status**: NOT_COVERED
**Remediation**: Implement WASM liboqs signing backend in bitshares-js
**Notes**: Requires WebAssembly build toolchain and Rust/C++ toolchain for ML-DSA-87/ML-KEM-1024 compilation to WASM

---

### JS-06: Independent audit not completed
**Severity**: Critical
**Check**: independent-audit
**Evidence**: pqc-js-sdk-audit subagent failed - free model allowance exhausted until 13 Dec 2026 22:54 UTC
**Fix**: Re-dispatch audit subagent after quota reset or obtain approval for external audit (Cure53/NCC/Trail of Bits)
**Status**: BLOCKED
**Remediation**: Wait for tooling quota reset or obtain paid model approval
**Notes**: Blocked until Dec 13, 2026 22:54 UTC

---

### JS-07: npm provenance
**Severity**: Important
**Check**: npm-provenance
**Evidence**: commit 6c65950 - npm provenance attestation configured in package.json
**Fix**: None required
**Status**: COMPLETE

---

### JS-08: Interop matrix incomplete
**Severity**: Important
**Check**: interop-matrix
**Evidence**: test/ecc/PQInterop.js - JS<->Python PQ memo round-trip verified; JS<->Python brainkey derivation byte-identical. Full interop matrix with shared vector corpus not yet available (depends on WP-C1 core fixtures)
**Fix**: Generate core golden fixtures and wire JS serializer to them
**Status**: NOT_COVERED
**Remediation**: Generate core js_operation_serializer fixtures and compare against JS serializer output

---

### JS-09: Wallet v2
**Severity**: Critical
**Check**: wallet-v2
**Evidence**: commits fe41b62/7b8de74 - WalletV2.js: AES-256-GCM + Argon2id; legacy v1 import
**Fix**: None required
**Status**: COMPLETE

---

### JS-10: PQ1 memo format
**Severity**: Critical
**Check**: pq1-format
**Evidence**: lib/ecc/src/pq_memo.js - PQ1 magic prefix + versioned payload
**Fix**: None required
**Status**: COMPLETE

---

### JS-11: Brainkey derivation
**Severity**: Critical
**Check**: brainkey-derivation
**Evidence**: commit 99f6eee - HKDF-SHA-384(brainkey, BTS-PQ-v1 || account_index || role); matches Python exactly
**Fix**: None required
**Status**: COMPLETE

---

### PY-08: PyPI trusted publishing
**Severity**: Critical
**Check**: pypi-attestations
**Evidence**: repos/python-bitshares/ - PyPI trusted publishing with attestations not yet implemented
**Fix**: Implement PyPI trusted publishing with attestations for 0.8-PQ release
**Status**: NOT_COVERED
**Remediation**: Configure PyPI trusted publishing and provenance attestations

---

### PY-09: Exchange conformance
**Severity**: Important
**Check**: exchange-conformance
**Evidence**: N/A - custodian reference implementation, deposit/withdraw parsers, exchange conformance test-suite not yet implemented
**Fix**: Implement custodian reference implementation and exchange conformance suite
**Status**: NOT_COVERED
**Remediation**: Implement custodian reference implementation (WP-P3)

---

### MQ-03: Pure ss_pq after sunset switch
**Severity**: Important
**Check**: pure-after-sunset
**Evidence**: bitsharesbase/pq/memo.py - hybrid flag exists but no automatic switch to pure ML-KEM-1024 after sunset
**Fix**: Add sunset-gated switch to use pure ML-KEM-1024 after HARDFORK_BTS_PQ_1_TIME
**Status**: NOT_COVERED
**Remediation**: Add time-gated switch to use pure ML-KEM-1024 shared secret after fork activation

---

### MQ-10: Prune-and-re-attest
**Severity**: Important
**Check**: prune-reattest
**Evidence**: N/A - registry entries not pruned and re-attested at hard fork
**Fix**: Implement prune-and-re-attest at HARDFORK_BTS_PQ_1_TIME
**Status**: NOT_COVERED
**Remediation**: Implement registry entry re-signing with PQ authority at fork activation

---

### MQ-11: Registry retirement at sunset
**Severity**: Important
**Check**: sunset-retirement
**Evidence**: N/A - PQ1 registry not retired at sunset T
**Fix**: Implement registry retirement at sunset T
**Status**: NOT_COVERED
**Remediation**: Implement registry retirement logic

---

### MQ-13: SNDL advisory
**Severity**: Minor
**Check**: sndl-advisory
**Evidence**: N/A - historical memo advisory not documented in release notes or wallet UI
**Fix**: Add SNDL advisory documentation stating historical memos are eventually public
**Status**: COMPLETE
**Commit**: d0b75ec (core/pq2-protocol - docs submodule bump)
**Evidence**: repos/bitshares-core/docs/SNDL-ADVISORY.md

---

### RS-01: Dual signing
**Severity**: Critical
**Check**: dual-signing
**Evidence**: N/A - OpenSSL 3.5 PQ provider path throws "provider signature not supported" for EVP_PKEY_sign
**Fix**: Implement dual LMS + ML-DSA-87 release signing pipeline
**Status**: NOT_COVERED
**Remediation**: Implement dual LMS SHA-256/192 + ML-DSA-87 release signing for binaries, Docker images, and source tags

---

### RS-02: LMS key management
**Severity**: Important
**Check**: lms-key-mgmt
**Evidence**: N/A - No HSM-backed LMS key/state management tooling
**Fix**: Implement HSM-backed LMS key/state management for release signing
**Status**: NOT_COVERED

---

### RS-03: GPG key rotation
**Severity**: Important
**Check**: gpg-rotation
**Evidence**: N/A - No GPG key rotation or key-transition document
**Fix**: Implement GPG key rotation and publish key-transition document
**Status**: NOT_COVERED

---

### RS-04: Gitian reproducibility
**Severity**: Important
**Check**: gitian-reproducible
**Evidence**: N/A - Gitian descriptors not updated for PQ reproducible builds
**Fix**: Update Gitian descriptors for reproducible PQ builds
**Status**: NOT_COVERED

---

### RS-05: SBOM/CBOM
**Severity**: Critical
**Check**: sbom-cbom
**Evidence**: CycloneDX CBOM committed to all repos: repos/bitshares-core/cyclonedx.json (e8db849), libraries/fc/cyclonedx.json (8d799b1), repos/bitshares-js/cyclonedx.json (352c204), repos/python-bitshares/cyclonedx.json (44cc8d6)
**Fix**: None required
**Status**: COMPLETE

---

### RS-06: npm provenance
**Severity**: Important
**Check**: npm-provenance
**Evidence**: commit 6c65950 - npm provenance attestation configured
**Fix**: None required
**Status**: COMPLETE

---

### RS-07: PyPI attestations
**Severity**: Important
**Check**: pypi-attestations
**Evidence**: repos/python-bitshares/ - PyPI trusted publishing not yet implemented
**Fix**: Implement PyPI trusted publishing with attestations for 0.8-PQ release
**Status**: NOT_COVERED

---

### RS-08: TLS 1.3 only
**Severity**: Important
**Check**: tls13-only
**Evidence**: repos/bitshares-js/lib/ws-tls.js - ws-tls wrapper defines RFC 10024 groups; TLS 1.3 enforcement not yet verified on all endpoints
**Fix**: Verify TLS 1.3 only on all endpoints; disable TLS 1.0/1.1
**Status**: QUALIFIED
**Remediation**: Verify TLS 1.3 enforcement on all RPC/WebSocket/seed-node endpoints

---

### RS-09: RFC 10024 hybrid groups
**Severity**: Important
**Check**: rfc10024-hybrids
**Evidence**: WP-J4 ws-tls.js defines RFC 10024 groups (X25519MLKEM768 default, SecP384r1MLKEM1024)
**Fix**: None required
**Status**: COMPLETE

---

### RS-10: P-384 interim certificates
**Severity**: Important
**Check**: p384-interim-certs
**Evidence**: N/A - P-384 interim certificates not yet deployed
**Fix**: Deploy P-384 interim certificates with hybrid KEX
**Status**: NOT_COVERED

---

### RS-11: MTC migration path
**Severity**: Minor
**Check**: mtc-path
**Evidence**: N/A - Merkle Tree Certificate migration path not documented
**Fix**: Document MTC migration path
**Status**: NOT_COVERED

---

### RS-14: ACVP vectors in CI
**Severity**: Important
**Check**: acvp-ci
**Evidence**: N/A - ACVP vectors not yet in CI for OpenSSL 3.5 backend
**Fix**: Add ACVP vectors to CI for OpenSSL 3.5 backend
**Status**: NOT_COVERED

---

### RS-15: Vendor PQC readiness
**Severity**: Minor
**Check**: vendor-readiness
**Evidence**: N/A - Vendor PQC readiness (ASD/CISA/NSA) not assessed
**Fix**: Assess vendor PQC readiness and record in CBOM notes
**Status**: NOT_COVERED

---

### MQ-03: Pure ss_pq after sunset switch
**Severity**: Important
**Check**: pure-after-sunset
**Evidence**: bitsharesbase/pq/memo.py - hybrid flag exists but no automatic switch to pure ML-KEM-1024 after sunset
**Fix**: Add sunset-gated switch to use pure ML-KEM-1024 after HARDFORK_BTS_PQ_1_TIME
**Status**: NOT_COVERED
**Remediation**: Add time-gated switch to use pure ML-KEM-1024 after fork activation

---

### CB-05: SNDL advisory text
**Severity**: Minor
**Check**: sndl-advisory
**Evidence**: N/A - historical memo advisory not published
**Fix**: Add SNDL advisory documentation stating historical memos are eventually public
**Status**: COMPLETE
**Commit**: d0b75ec (core/pq2-protocol - docs submodule bump)
**Evidence**: repos/bitshares-core/docs/SNDL-ADVISORY.md

---

### CB-04: Six-action checklist
**Severity**: Important
**Check**: six-action-checklist
**Evidence**: PP-26-4956 six-action checklist partially applied: inventory (CBOM) done, TLS 1.3 with RFC 10024 (WP-J4) done, PQC CAs/roots not done, replace certs/PKI/code-signing not done, update software/firmware (WP-C0) done, triage non-upgradable systems not done
**Fix**: Complete remaining PP-26-4956 actions
**Status**: PARTIALLY COMPLETE
**Remediation**: Complete remaining PP-26-4956 actions: PQC CAs/roots, code-signing, triage non-upgradable systems

---

## Phase 2: Important Fixes (Days 4-7)

### PQ-03: SLH-DSA compile-time gate
**Severity**: Important
**Check**: slhdsa
**Evidence**: libraries/fc/include/fc/crypto/slhdsa.hpp - SLH-DSA exposed via agility registry only; not compiled into default consensus — correct, but needs compile-time gate verification
**Fix**: Verify SLH-DSA is behind FC_PQ_BACKEND compile flag and never compiled into consensus path
**Status**: NOT_COVERED

### PQ-04: Hybrid combiner edge vectors
**Severity**: Important
**Check**: hybrid-combiner
**Evidence**: libraries/fc/src/crypto/hybrid.cpp - HKDF-SHA-384 combiner implemented correctly; Wycheproof-style edge vectors not yet created
**Fix**: Add Wycheproof-style edge case test vectors for the combiner
**Status**: NOT_COVERED

### PQ-07: SLH-DSA key sizes hardcoded
**Severity**: Minor
**Check**: value-types
**Evidence**: libraries/fc/include/fc/crypto/slhdsa.hpp:32-38 - SLH_DSA_128S_PUBLIC_KEY_SIZE = 32, SLH_DSA_256S_PUBLIC_KEY_SIZE = 64 — hardcoded constants, should come from variant registry
**Fix**: Replace hardcoded sizes with variant registry lookups
**Status**: NOT_COVERED

### JS-04: JS PQ policy
**Severity**: Important
**Check**: js-pq-policy
**Evidence**: repos/bitshares-js/lib/pq.js - @noble/secp256k1 for verification-tier only; high-value signing stub present but not wired to WASM/native
**Fix**: Complete WASM liboqs wiring (see JS-05)
**Status**: NOT_COVERED

### RS-08: TLS 1.3 only
**Severity**: Important
**Check**: tls13-only
**Evidence**: repos/bitshares-js/lib/ws-tls.js - ws-tls wrapper defines RFC 10024 groups; TLS 1.3 enforcement not yet verified on all endpoints
**Fix**: Verify TLS 1.3 only on all endpoints; disable TLS 1.0/1.1
**Status**: QUALIFIED

---

## Phase 3: Verification (Days 8-10)

| Action | Evidence |
|--------|----------|
| Re-run all audit skills | All gates GO |
| Re-run all PQ tests | 69+ tests pass |
| Rebuild witness_node | Build succeeds |
| Run interop matrix | All backends match |
| Deploy testnet | AX-3 rehearsal |

---

## Verification Criteria

A repair is complete when:

1. All audit JSON files show `gate: "GO"` (not GO_WITH_CONDITIONS or NO_GO)
2. All Critical findings have `verdict: "PASS"`
3. All Important findings have `verdict: "PASS"` or `verdict: "QUALIFIED"` with documented justification
4. `witness_node` builds and links without errors
5. All 69+ Python PQ tests pass
6. All 43+ JS PQ tests pass
7. Interop matrix CI job runs and passes on all six backends

---

## Commit History Reference

- `repos/bitshares-core`: `768f0cb` (HEAD of core/pq2-protocol, rebased on develop `1f65804`)
- `repos/python-bitshares`: `cbf730f` (HEAD of py/pq2-bitshares)
- `repos/bitshares-js`: `0d3771f` (HEAD of js/pq1-serialize)
- `/workspace`: `b168374` (audit plan and tooling commit)

---

## Next Immediate Actions

1. **Start Phase 1 repairs** — begin with PQ-08 (dudect tests), PQ-09 (golden fixtures), PQ-10 (std::rand() replacement)
2. **Re-dispatch pqc-js-sdk-audit subagent** after Dec 13, 2026 22:54 UTC
3. **Obtain external audit funding approval** for Python SDK and JS SDK
4. **Implement CI interop matrix job** — currently only specified, not built
5. **Deploy testnet** and run AX-3 rehearsal
