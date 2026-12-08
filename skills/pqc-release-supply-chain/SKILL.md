---
name: pqc-release-supply-chain
description: >
  Use when auditing release supply chain (WP-C7, Plan Tasks 0.6, 5.4):
  dual LMS + ML-DSA-87 release signing, SBOM + CycloneDX CBOM per repo,
  npm provenance and PyPI trusted publishing, reproducible builds.
  Triggers: reviewing .github/workflows/release.yml, tooling/sign_release.py,
  and the CBOM generators.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Release Supply Chain Audit (BTS-PQ-1-A3 Aligned)

## Overview

Supply chain integrity is a consensus requirement. Every release artifact
is signed with dual signatures: LMS (stateful hash-based, for long-term
verification) and ML-DSA-87 (CNSA 2.0). SBOM (Software Bill of Materials)
and CBOM (Cryptographic Bill of Materials) are generated per repo.
npm provenance and PyPI trusted publishing are enforced.

This skill aligns with **Spec Section 8.2** and **Plan Tasks 0.6, 5.4**.
It covers acceptance gates **AX-R19, AX-R20**.

## When to Use

- Verifying dual LMS + ML-DSA-87 release signing
- Checking SBOM (CycloneDX) and CBOM per repo
- Auditing npm provenance (GitHub OIDC) and PyPI trusted publishing
- Validating reproducible builds

Do NOT use for: implementation audits (other skills), BSIP review.

## Rules (no exceptions)

1. **Dual signature mandatory.** Every release artifact (tarball, docker
   image, npm package, PyPI wheel) carries both LMS and ML-DSA-87
   signatures. LMS key is HSM-backed, one-time use. ML-DSA-87 key is
   the project's long-term PQ signing key.

2. **SBOM + CBOM per repo.** Four repos (bitshares-core, bitshares-fc,
   bitshares-js, python-bitshares) each produce:
   - SBOM: CycloneDX with all dependencies, licenses, hashes
   - CBOM: CycloneDX with algorithm pins, backend versions, KAT status

3. **npm provenance.** GitHub OIDC token used for npm publish. No
   long-lived npm tokens. Provenance attestation verifiable.

4. **PyPI trusted publishing.** GitHub OIDC trusted publisher configured.
   No password or API token in CI.

5. **Reproducible builds.** Given same source commit and toolchain,
   build output is byte-identical. Build info recorded in CBOM.

6. **CBOM records algorithm pins.** Exact algorithm versions, backend
   versions (OpenSSL 3.5.0, AWS-LC 2024-XX-XX, liboqs 0.11.0), KAT
   pass/fail status per backend.

## Checklist (every item, in order)

### Dual Signing

1. **LMS signing key.** HSM-backed, one-time state. State stored in
   HSM, not on disk. Release script signs with LMS first, then ML-DSA-87.
   Evidence: tooling/sign_release.py.
   **Plan Task 5.4**

2. **ML-DSA-87 signing key.** Project long-term PQ key. Stored in HSM
   or secure enclave. Evidence: tooling/sign_release.py.
   **Plan Task 5.4**

3. **Both signatures on every artifact.** Tarball, docker, npm, PyPI.
   Verification script checks both. Evidence: tooling/verify_release.py.
   **Plan Task 5.4**

### SBOM and CBOM

4. **CycloneDX SBOM per repo.** bitshares-core, bitshares-fc, bitshares-js,
   python-bitshares. Includes all deps, licenses, hashes. Evidence:
   tooling/generate_cbom.py, tooling/generate_sbom.py.
   **Plan Task 5.4**

5. **CycloneDX CBOM per repo.** Includes: algorithm names (ML-DSA-87,
   ML-KEM-1024, SLH-DSA-128s, SLH-DSA-256s, AES-256-GCM, Argon2id,
   HKDF-SHA-384), backend versions (OpenSSL, AWS-LC, liboqs), KAT
   status per backend (PASS/FAIL/SKIP), key sizes, signature sizes.
   Evidence: tooling/generate_cbom.py.
   **Plan Task 5.4**

6. **CBOM in release artifacts.** SBOM and CBOM bundled with release
   tarball and docker image. Evidence: release.yml.
   **Plan Task 5.4**

### Publishing

7. **npm provenance.** GitHub OIDC token, no long-lived token.
   Provenance attestation published. Evidence: .github/workflows/release.yml
   for bitshares-js.
   **Plan Task 5.4**

8. **PyPI trusted publishing.** GitHub OIDC trusted publisher configured.
   No password/API token. Evidence: .github/workflows/release.yml
   for python-bitshares.
   **Plan Task 5.4**

### Reproducible Builds

9. **Reproducible build verification.** Two independent builds from same
   commit + toolchain produce byte-identical outputs. Evidence:
   tooling/verify_reproducible.py.
   **Plan Task 5.4**

10. **Build info in CBOM.** Compiler version, flags, dependency versions,
    timestamps (if any). Evidence: CBOM buildInfo section.
    **Plan Task 5.4**

## Output

```json
{"skill":"pqc-release-supply-chain","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"RS-01","severity":"Critical|Important|Minor|Note","check":"lms-sign|mldsa-sign|both-sigs|sbom|cbom|npm-provenance|pypi-trusted|reproducible|build-info","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["artifacts not verified"]}
```

Severity: `Critical` = single signature, missing SBOM/CBOM, long-lived npm
token, PyPI password in CI, non-reproducible build. `Important` = CBOM
missing algorithm pins, KAT status not recorded. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Only one signature (LMS or ML-DSA-87) on release artifact.
- LMS key state not HSM-backed or reused.
- SBOM or CBOM missing for any of the 4 repos.
- npm publish uses long-lived token.
- PyPI publish uses password or API token.
- Two builds from same commit produce different output.
- CBOM doesn't list exact backend versions and KAT status.