# Implementation plan: release signing with SoftHSM

Date: 2026-12-13
Spec: `docs/superpowers/specs/2026-12-13-release-signing-hsm-design.md`
Findings: R8-AD-11, R8-AD-12

## Constraints

- SoftHSM 2.6.1 is the accepted vault. Do not require a hardware HSM.
- OpenSSL 3.5.10 and pyhsslms 2.0.1 are available locally.
- Ubuntu GitHub runners can install SoftHSM with apt. The release job runs
  on a self-hosted runner.
- Every task adds or updates a test before implementation.
- Builds and test runs use `nice -n 19`.

## Task 1: Pin dependencies

Files: `tooling/requirements-release-signing.txt`, `REQUIREMENTS.md`

1. Record `pyhsslms==2.0.1` and `python-pkcs11==0.10.1` with the SHA-256
   of their platform wheels.
2. Document `softhsm2==2.6.1`, OpenSSL 3.5, and the local extraction
   procedure for hosts without root.
3. Document the upgrade rule: new version only after the full test suite
   passes on a fresh token.

Acceptance: `uv pip install --require-hashes` resolves the pinned wheels.

## Task 2: Shamir secret sharing

Files: `tooling/secret_sharing.py`, `tooling/tests/test_secret_sharing.py`

1. Write tests first: every 3-subset of 5 reconstructs; 2 shares fail;
   duplicate indices fail; mixed thresholds fail; empty secret fails;
   deterministic polynomial check with a fixed RNG.
2. Implement GF(256) arithmetic with log and exp tables, a random
   polynomial per byte, and share serialization with magic and indices.
3. Add `split` and `combine` subcommands that read and write files with
   mode 0600.

Acceptance: AX-RS-10.

## Task 3: SoftHSM vault

Files: `tooling/release_signing/vault.py`,
`tooling/tests/test_release_signing.py`

1. Test helper starts a temporary SoftHSM token with `softhsm2-util` and a
   temporary `softhsm2.conf`.
2. Tests: seal and unseal round-trip; tampered ciphertext fails; wrong
   object name fails; the AES key reports `CKA_EXTRACTABLE=false`; a
   second process can open the same token.
3. Implement `SoftHsmVault` with lazy PKCS#11 import, key lookup by label,
   key creation, seal, and unseal.
4. Implement `PlaintextVault` for `--vault none` that writes bytes
   unchanged and requires an explicit flag. It is not used in release.

Acceptance: AX-RS-6.

## Task 4: ML-DSA-87 backend

Files: `tooling/release_signing/mldsa.py`, tests

1. Tests: OpenSSL reports ML-DSA-87; keygen writes a public PEM; sign and
   verify; one-bit artifact change fails; missing OpenSSL exits with a
   clear error.
2. Implement `OpenSslMlDsa87` with `available()`, `generate()`, `sign()`,
   `verify()`, and `implementation_name()`.
3. Implement `LibOqsMlDsa87` fallback behind the same interface.
4. Verify the signature length is 4627 bytes for ML-DSA-87.

Acceptance: AX-RS-4, AX-RS-5.

## Task 5: LMS backend with reservation ledger

Files: `tooling/release_signing/lms.py`, tests

1. Tests: H5 key signs 32 messages; the 33rd is refused; the ledger
   advances; restart preserves state; restoring an older sealed key burns
   or aborts; the lock rejects a second signer.
2. Implement `LmsSigner` with `generate()`, `load()`, `sign()`,
   `remaining()`, `public_key_bytes()`, and `fingerprint()`.
3. Implement the ledger state machine from spec section 6 with atomic
   sealed writes, fsync, and `fcntl.flock`.
4. Burn reserved indices with random dummy messages, never with real
   artifacts.

Acceptance: AX-RS-1, AX-RS-2, AX-RS-3, AX-RS-11.

## Task 6: Dual signing and verification

Files: `tooling/release_signing/dual.py`, tests

1. Tests: dual JSON v2 fields; `dual_signed` false when one leg fails;
   placeholder legs recorded; v1 read compatibility; tampered artifact
   rejected; public key fingerprint mismatch rejected.
2. Implement `sign_artifact`, `sign_docker_manifest`, `verify_artifact`,
   and `write_dual`.
3. Keep legacy top-level `lms_signature` and `mldsa87_signature` fields so
   `verify_release.py` keeps working during migration.
4. Write outputs atomically and only after both legs verify.

Acceptance: AX-RS-7, AX-RS-12.

## Task 7: CLI

Files: `tooling/release_signing/cli.py`, `tooling/release_sign.py`, tests

1. Tests: `keygen`, `sign`, `verify`, `inspect`; exit codes 1, 2, 3;
   missing key writes no output; `--allow-placeholder` behavior;
   `--require-real` overrides placeholder.
2. Implement the subcommands from spec section 9.
3. Keep a legacy path for the old `--artifact`/`--verify` flags so existing
   scripts do not break.
4. Read the PIN from env, file, or prompt, never argv.

Acceptance: AX-RS-8, AX-RS-9.

## Task 8: Update verify_release.py

Files: `tooling/verify_release.py`

1. Delegate to the new `dual.verify_artifact` and `dual.load_public_keys`.
2. Accept `--lms-pub` and `--mldsa-pub`.
3. Keep `--artifacts-dir` and the existing exit behavior.

Acceptance: `--artifacts-dir` verifies a directory of v2 signatures.

## Task 9: Runbook and workflow

Files: `docs/release-signing-runbook.md`,
`.github/workflows/release-sign.yml`, `ci.yml`

1. Write the ceremony: host preparation, token init, keygen, sealing,
   Shamir split, backups, release run, rotation, incident response.
2. Add a manual workflow that targets a self-hosted `release-signer`
   runner, uses the `release-signing` environment, and signs and verifies
   with `--require-real`.
3. Add a CI job that installs SoftHSM, installs pinned dependencies, and
   runs the release signing tests.

Acceptance: workflow YAML parses; the CI job runs the tests in a clean
Ubuntu 24.04 container.

## Task 10: Full verification

1. Run `nice -n 19 python3 -m unittest discover -s tooling/tests -v`.
2. Run a real end-to-end signing with an ephemeral SoftHSM token and H5
   LMS key.
3. Run an independent verification from a second process with public keys
   only.
4. Write `build/audit-round-release-signing/release-signing-audit.json`
   with gate, evidence, and `auditor_model`.
5. Update TODO and FIXME, then commit one logical change per task or one
   squashed commit with a conventional message. Record the commit hash in
   the audit evidence.

Acceptance: all AX-RS tests pass and the audit gate is GO.
