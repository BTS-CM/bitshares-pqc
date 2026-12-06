---
name: pqc-release-supply-chain
description: >
  Use when auditing release signing and supply chain (Section 8.2, WP-C7):
  dual LMS SHA-256/192 (SP 800-208, HSM-backed one-time key state) plus
  ML-DSA-87 signing of node/wallet binaries, Docker images, and source
  tags; expired GPG key rotation; Gitian reproducible builds extended to
  PQ signatures; SBOM + CycloneDX CBOM per release; npm provenance and
  PyPI trusted publishing with attestations; vendor PQC readiness against
  ASD/CISA/NSA vendor questions. Also covers transport security
  (Section 8.1): TLS 1.3 only, RFC 10024 hybrid groups
  (X25519MLKEM768 default, SecP384r1MLKEM1024 for .gov-aligned), P-384
  interim certs, private ML-DSA pinning, Let's Encrypt MTC migration.
  Triggers: reviewing release signing pipeline, Gitian descriptors, SBOM
  generation, and TLS endpoint configuration.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Release and Supply Chain Audit

## Overview

Node and wallet binaries, Docker images, and source tags are dual-signed
with LMS SHA-256/192 (SP 800-208, HSM-backed one-time key state) plus
ML-DSA-87. Expired GPG keys are rotated out of the release process and the
key-transition document is published. Gitian reproducible builds are
retained and extended to produce the PQ signatures reproducibly. Every
release publishes an SBOM plus the repo CBOM (CycloneDX with the
cryptographic components enumerated). npm packages ship provenance
attestations; Python packages ship PyPI attestations via trusted
publishing. Vendor PQC readiness is assessed against the published
ASD/CISA/NSA vendor questions and recorded in the CBOM notes.

Transport security (Section 8.1): all node RPC, WebSocket, seed-node,
faucet, and explorer endpoints move to TLS 1.3 only, terminated by
OpenSSL 3.5 / AWS-LC s2n-tls / nginx builds that negotiate RFC 10024
hybrid groups: X25519MLKEM768 (default) and SecP384r1MLKEM1024
(.gov-aligned). TLS 1.0/1.1 and non-PQ groups are disabled. Interim
certificate posture: classical P-384 ECDSA certificates from the existing
Web PKI with hybrid KEX for confidentiality now; ML-DSA or composite
ML-DSA certificates pinned for private/known-party RPC endpoints
immediately; migration to Merkle Tree Certificate (MTC) profiles when
Let's Encrypt makes them generally available (early Feb 2027 target), a
configuration change, not a code change, by design.

FIPS posture (Section 8.3): FIPS-aligned builds use AWS-LC (FIPS 3.1
CMVP-validated with ML-KEM; FIPS 4.x adds ML-DSA); OpenSSL 3.5 is the
default backend for general builds with native ML-KEM/ML-DSA/SLH-DSA;
liboqs is behind a CMake flag for agility and interop testing only, never
shipped as a production validation claim. ACVP vectors exercised in CI.

## When to Use

- Auditing the dual LMS + ML-DSA-87 release signing pipeline
- Reviewing Gitian descriptor updates for reproducible PQ signatures
- Checking SBOM/CBOM generation into release artifacts
- Verifying GPG key rotation and the key-transition document
- Auditing npm provenance and PyPI trusted publishing with attestations
- Reviewing TLS 1.3 + RFC 10024 hybrid group configuration on endpoints
- Checking P-384 interim certs and private ML-DSA pinning
- Verifying FIPS backend selection (AWS-LC vs OpenSSL 3.5 vs liboqs flag)
- Confirming ACVP vectors exercised in CI

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), P2P
handshake (pqc-p2p-transport-audit), or wallet v2 (pqc-wallet-v2-audit).

## Rules (no exceptions)

1. **Dual signing on every release.** LMS SHA-256/192 (HSM-backed one-time
   key state) plus ML-DSA-87 over binaries, Docker images, and source tags.
   Single-signature releases are not shipped.
2. **Expired GPG keys rotated.** Expired keys removed from the release
   process; key-transition document published.
3. **Gitian reproducible builds.** PQ signatures produced reproducibly;
   reproducible build of the PQ release matches across two environments
   (AX-C7).
4. **SBOM + CBOM per release.** Every release publishes an SBOM plus the
   CycloneDX CBOM with cryptographic components enumerated.
5. **Provenance attestations.** npm packages ship provenance; Python
   packages ship PyPI attestations via trusted publishing.
6. **TLS 1.3 only.** TLS 1.0/1.1 and non-PQ groups disabled on all RPC,
   WebSocket, seed-node, faucet, and explorer endpoints.
7. **RFC 10024 hybrid groups.** X25519MLKEM768 default; SecP384r1MLKEM1024
   for .gov-aligned clients.
8. **P-384 interim certs.** Classical P-384 ECDSA from existing Web PKI
   with hybrid KEX now; ML-DSA/composite pinned for private endpoints;
   MTC migration when Let's Encrypt GA (config change only).
9. **liboqs is agility-only.** Behind a CMake flag for agility/interop
   testing; never shipped as a production validation claim.
10. **ACVP vectors in CI.** AWS-LC and OpenSSL 3.5 backends exercised
    against ACVP vectors in CI.

## Checklist (every item, in order)

1. **Dual signing implemented.** Release pipeline signs binaries, Docker
   images, and source tags with both LMS and ML-DSA-87; verifier script
   checks dual signatures end-to-end (AX-C7).
2. **LMS key/state management.** HSM-backed tooling for LMS one-time key
   state; no key state reuse.
3. **GPG key rotation.** Expired keys removed; key-transition document
   published.
4. **Gitian descriptors updated.** Reproducible PQ release build matches
   across two environments.
5. **SBOM + CBOM in release artifact.** SBOM plus CycloneDX CBOM published
   with every release.
6. **npm provenance.** Provenance attestations configured for npm packages.
7. **PyPI trusted publishing.** Python packages ship attestations via
   trusted publishing.
8. **TLS 1.3 only on endpoints.** TLS 1.0/1.1 disabled; non-PQ groups
   disabled; verified on RPC/WS/seed/faucet/explorer.
9. **RFC 10024 hybrid groups negotiated.** X25519MLKEM768 default;
   SecP384r1MLKEM1024 for .gov-aligned; test connection to hybrid endpoint.
10. **P-384 interim certs deployed.** P-384 ECDSA certs with hybrid KEX;
    ML-DSA/composite pinned for private RPC endpoints.
11. **MTC migration path documented.** Let's Encrypt MTC target noted as
    configuration change, not code change.
12. **FIPS backend documented.** AWS-LC for FIPS-aligned builds; OpenSSL
    3.5 default; liboqs behind CMake flag (agility/interop only).
13. **ACVP vectors in CI.** CI runs ACVP vectors for ML-KEM/ML-DSA on the
    selected backends.
14. **Vendor PQC readiness.** ASD/CISA/NSA vendor questions assessed and
    recorded in CBOM notes.

## Output

```json
{"skill":"pqc-release-supply-chain","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"RS-01","severity":"Critical|Important|Minor|Note","check":"dual-signing|lms-key-mgmt|gpg-rotation|gitian-reproducible|sbom-cbom|npm-provenance|pypi-attestations|tls13-only|rfc10024-hybrids|p384-interim-certs|mtc-path|fips-backend|liboqs-agility-only|acvp-ci|vendor-readiness","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["endpoints not tested"]}
```

Severity: `Critical` = single-signature release shipped, expired GPG keys
still in use, liboqs shipped as production validation claim, TLS 1.0/1.1
enabled, no SBOM/CBOM with release. `Important` = Gitian build not
reproducible across two environments, ACVP vectors not in CI, P-384 interim
certs not deployed, MTC migration path undocumented. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- Release signed with only one algorithm (LMS or ML-DSA, not both).
- Expired GPG keys still in the release process.
- liboqs presented as a production FIPS validation claim.
- TLS 1.0/1.1 or non-PQ groups enabled on any endpoint.
- No SBOM or CBOM published with a release.
- ACVP vectors not exercised in CI for the selected backends.