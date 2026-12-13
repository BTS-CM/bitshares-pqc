# Release signing with SoftHSM and dual PQ signatures

Status: approved for implementation
Date: 2026-12-13
Work package: WP-C7, audit findings R8-AD-11 and R8-AD-12

## 1. Purpose

Release artifacts carry two signatures. LMS over SHA-256 is the classical
leg. ML-DSA-87 is the post-quantum leg. An attacker must break both to forge
a release. This document specifies how the two private keys are stored,
used, backed up, and verified.

The specification's preferred storage is a hardware HSM. No shipping
hardware HSM implements LMS or ML-DSA-87 in 2026. SoftHSM 2.6.1 implements
PKCS#11 AES, so this design uses SoftHSM as a key vault and performs the
signature operations in the signing process. The HSM migration path is a
backend swap, not a format change.

Normative references, highest priority first:

1. FIPS 204, ML-DSA.
2. NIST SP 800-208, stateful hash-based signatures.
3. RFC 8554, LMS and HSS.
4. BTS-PQ-1 Base Specification, sections on release signing and HSM-backed
   one-time key state.
5. This document.

## 2. Goals

1. Produce real LMS and ML-DSA-87 signatures over release artifacts.
2. Never release a signature that did not verify against the public key.
3. Never reuse an LMS one-time key index, even after a crash or a restore
   from backup.
4. Keep private key bytes encrypted at rest under a non-extractable SoftHSM
   AES key.
5. Fail closed when a backend, key, vault, or public key is missing.
6. Detect tampering with the artifact, the dual signature file, the sealed
   key blobs, and the LMS ledger.
7. Keep the release ceremony manual and auditable.
8. Support key backup with a threshold split of the token PIN.

## 3. Non-goals

1. Hardware HSM integration. The vault interface accepts any PKCS#11
   module, so a future YubiHSM or NetHSM with PQC support replaces SoftHSM
   by changing the module path.
2. Protecting key bytes from a compromised signing host while a signature
   is in progress. LMS and ML-DSA-87 private keys enter process memory
   during signing. SoftHSM protects them at rest and prevents extraction.
3. Online key transparency. The design records the LMS index in the dual
   signature so a future append-only log can detect rollback.

## 4. Threat model

| Threat | Control |
|--------|---------|
| Stolen disk or backup | Keys sealed with AES-256-GCM under a non-extractable SoftHSM key. |
| Stolen key file | Ciphertext only. The vault key cannot be exported. |
| Offline brute force of the token PIN | PIN is 32 random bytes, split 3-of-5 with Shamir. |
| Concurrent signing on two hosts | Exclusive file lock plus SoftHSM token lock. |
| Crash after signing, before state commit | Reserve the index before signing. Burn reserved indices on recovery. |
| Restore of an old key plus ledger pair | Ledger and key blob are sealed together. A large index gap aborts and requires manual recovery. Rollback of the whole token directory is a residual risk. |
| Tampered artifact | SHA-256 and SHA-384 bindings plus signature verification. |
| Tampered dual JSON | Both signatures cover the artifact, not the JSON. Verification recomputes digests and verifies both legs. |
| Missing backend | Exit non-zero. Placeholders require an explicit flag. |
| Wrong public key | Signature verification fails. Key fingerprints are recorded. |
| Forgery of one leg | The other leg still holds. Both must break. |

## 5. Architecture

```
release_sign.py
  ├── vault.py      SoftHSM PKCS#11 AES-256-GCM seal/unseal
  ├── lms.py        pyhsslms HSS/LMS signer with reservation ledger
  ├── mldsa.py      OpenSSL 3.5 ML-DSA-87 signer, liboqs fallback
  ├── dual.py       dual signature JSON, verification, fingerprints
  └── cli.py        keygen, sign, verify, inspect
```

### 5.1 Vault

The vault opens a PKCS#11 token and finds or creates one AES-256 key with
`CKA_EXTRACTABLE=false` and `CKA_SENSITIVE=true`. Every sealed object uses
AES-256-GCM with a 12-byte random nonce and a 128-bit tag. The associated
data binds the object name and the blob version:

```
AAD = b"BTS-PQ-1 release vault v1:" + name.encode("utf-8")
```

Blob layout:

```
offset  size  field
0       4     magic "BTSV"
4       1     version, 1
5       2     name length, big endian
7       N     name
7+N     12    nonce
19+N    M     ciphertext || GCM tag
```

The name is duplicated in the clear so a blob cannot be swapped with
another object without a decrypt failure. The AAD binds the name
cryptographically.

The vault PIN is read from `BTS_HSM_PIN`, from a file named by
`--hsm-pin-file`, or from an interactive prompt in that order. The PIN is
never accepted on the command line.

The vault module path defaults to `BTS_PKCS11_MODULE`, then to
`/usr/lib/softhsm/libsofthsm2.so`, then to common Debian and Fedora paths.
The token label defaults to `BTS_RELEASE_HSM_TOKEN` or `bitshares-release`.

### 5.2 LMS backend

`pyhsslms` implements RFC 8554 and SP 800-208. Default parameters are
`lms_sha256_m32_h10` and `lmots_sha256_n32_w8`, which give 1024 signatures
per HSS level. `keygen` accepts `h5`, `h10`, or `h15` for testing and for
longer-lived keys.

pyhsslms stores the one-time index inside the `.prv` file and rewrites that
file on every signature. The backend therefore treats the `.prv` file as
authoritative and adds a sealed ledger that records the highest index
reserved or used.

### 5.3 ML-DSA-87 backend

Primary backend is the OpenSSL 3.5 CLI:

```
openssl genpkey -algorithm ML-DSA-87 -out key.pem
openssl pkeyutl -sign -inkey key.pem -rawin -in artifact -out signature
openssl pkeyutl -verify -pubin -inkey key.pub -rawin -in artifact -sigfile signature
```

OpenSSL 3.5.0 or newer is required. The tool checks that
`openssl list -signature-algorithms` reports `ML-DSA-87`. The signature is
4627 bytes.

Fallback is `liboqs-python` when OpenSSL is too old. The fallback uses
`oqs.Signature("ML-DSA-87")`. The backend records which implementation
produced the signature in the dual JSON.

### 5.4 Private key generation

`keygen` is explicit. `sign` never generates keys.

LMS keygen writes `<name>.pub` in clear and seals `<name>.prv` to
`<name>.prv.enc`. ML-DSA keygen writes `<name>.pub` (PEM) in clear and
seals the private PEM to `<name>.key.enc`. The command writes
`release-keys.json` with public fingerprints, algorithms, creation time,
and the LMS maximum signature count.

## 6. LMS reservation protocol

The invariant is: no index below `ledger.used` is ever signed with a
released signature. An index may be burned, never reused.

State:

```
ledger = {
  "version": 1,
  "used": int,             # highest index reserved, 1-based count
  "status": "signed" | "reserved",
  "max": int,
  "key_fingerprint": "sha256:..."
}
```

Signing an artifact:

1. Acquire an exclusive non-blocking lock on `<name>.lock`. Abort if held.
2. Unseal the ledger. Abort if the key fingerprint does not match the
   public key.
3. Unseal `<name>.prv` into a private temporary directory on tmpfs.
4. Load the private key. Compute `used_key = max - remaining`.
5. Reconcile:
   - `used_key == ledger.used`: continue.
   - `used_key > ledger.used`: the previous run advanced the key but not
     the ledger. Set `ledger.used = used_key`. Continue.
   - `used_key < ledger.used`: indices were used and the key rolled back.
     If `ledger.used - used_key <= 4`, sign that many random dummy
     messages to burn the gap, then set `ledger.used = used_key`.
     Otherwise abort with `rollback detected` and require manual recovery.
6. Reserve index `ledger.used`: write `used = used_key + 1`,
   `status = "reserved"`, fsync the file, and atomically replace the sealed
   ledger.
7. Sign the artifact.
8. Re-seal the updated `.prv` atomically.
9. Write `used = used_key + 1`, `status = "signed"` and fsync.
10. Verify the signature with the public key. Abort without writing output
    if verification fails.
11. Release the lock. Wipe the temporary directory.

A crash between steps 6 and 8 leaves `status = "reserved"` and the key at
the reserved index. Recovery sees `used_key < ledger.used` by one and burns
the index. A crash between steps 8 and 9 leaves `used_key > ledger.used`;
recovery advances the ledger. Neither path reuses an index.

The ledger is sealed by the vault. An attacker cannot change `used`
without the vault key. An attacker who restores both the token directory
and the key directory to an old consistent state defeats the ledger. The
dual JSON records `lms_index` so publication to an append-only location
makes that rollback detectable. This is a documented residual risk.

## 7. ML-DSA-87 signing

ML-DSA-87 is stateless. The backend unseals the private PEM to a 0600 file
in the same tmpfs directory, runs OpenSSL, verifies, shreds the file, and
removes the directory. No index or ledger is involved.

## 8. Dual signature file, version 2

```json
{
  "version": 2,
  "artifact": "witness_node",
  "artifact_size": 12345678,
  "sha256": "hex",
  "sha384": "hex",
  "created_utc": "2026-12-13T00:00:00Z",
  "lms": {
    "algorithm": "LMS_SHA256_M32_H10/LMOTS_SHA256_N32_W8",
    "signature": "hex",
    "signature_bytes": 1456,
    "public_key_sha256": "hex",
    "lms_index": 7,
    "verified": true
  },
  "mldsa87": {
    "algorithm": "ML-DSA-87",
    "implementation": "openssl-3.5.10",
    "signature": "hex",
    "signature_bytes": 4627,
    "public_key_sha256": "hex",
    "verified": true
  },
  "dual_signed": true,
  "real_signatures": true,
  "placeholder_legs": []
}
```

Version 1 files remain readable. Verification accepts both versions and
uses `lms.signature` or the legacy `lms_signature` field. New files are
version 2.

`dual_signed` is true only when both signatures verified. `real_signatures`
is true only when neither leg is a placeholder. Placeholders set
`real_signatures=false`, list the legs in `placeholder_legs`, and are
written only with `--allow-placeholder`.

## 9. Command line contract

```
release_sign.py keygen
    --lms-key NAME --mldsa-key NAME --out-dir DIR
    [--lms-params h5|h10|h15] [--vault softhsm|none]
    [--hsm-module PATH] [--hsm-token LABEL] [--hsm-pin-file FILE]
    [--allow-plaintext-keys]

release_sign.py sign
    --artifact PATH [--artifact PATH ...]
    [--docker-manifest PATH ...]
    --out-dir DIR --lms-key NAME --mldsa-key NAME
    [--vault softhsm|none] [--hsm-module PATH] [--hsm-token LABEL]
    [--hsm-pin-file FILE] [--allow-plaintext-keys]
    [--allow-placeholder] [--require-real]

release_sign.py verify
    --artifact PATH --dual PATH
    [--lms-pub PATH] [--mldsa-pub PATH]
    [--artifacts-dir DIR]

release_sign.py inspect --lms-key NAME --mldsa-key NAME
```

Exit codes:

| Code | Meaning |
|------|---------|
| 0 | Success. All required legs signed and verified. |
| 1 | Verification failed, rollback detected, or lock held. |
| 2 | Usage error, missing backend, missing key, missing vault. |
| 3 | Placeholder emitted without `--allow-placeholder`. |

`sign` defaults to fail closed. A missing backend or key exits 2. A
placeholder requires `--allow-placeholder` and then exits 0 with
`real_signatures=false`. `--require-real` makes placeholders an error even
when `--allow-placeholder` is present.

`--vault none` requires `--allow-plaintext-keys` and is for local tests
only. The release workflow uses `--vault softhsm --require-real`.

## 10. Backup and threshold recovery

The SoftHSM token directory contains the vault key. Back it up as a
tarball encrypted with a key derived from a 32-byte recovery secret. Split
the recovery secret with Shamir 3-of-5. Store each share with one release
engineer.

`secret_sharing.py` implements Shamir over GF(256):

```
secret_sharing.py split --secret-file FILE --threshold 3 --shares 5 --out-dir DIR
secret_sharing.py combine --share FILE [--share FILE ...] --out FILE
```

Share format is `BTS1` magic, one byte threshold, one byte index, then one
byte per secret byte. At least two shares are required. The tool rejects
duplicate indices, inconsistent thresholds, wrong lengths, and fewer than
threshold shares.

The token PIN is generated as 32 random bytes, encoded as lowercase hex,
and split the same way. The signing host reconstructs the PIN from shares
at release time. It never stores the full PIN.

## 11. Release workflow

`.github/workflows/release-sign.yml` is manual (`workflow_dispatch`) and
targets a self-hosted runner labeled `release-signer`. GitHub-hosted
runners must not hold release keys. The job uses the `release-signing`
environment with required reviewers.

Inputs: version, ref, artifact list. The workflow:

1. Checks out the ref.
2. Verifies OpenSSL reports ML-DSA-87.
3. Installs pinned `pyhsslms` and `python-pkcs11` from a hashed
   requirements file.
4. Checks that the SoftHSM token and sealed keys exist.
5. Reconstructs the PIN from shares provided by the environment, or uses
   a pre-unlocked token on the self-hosted host.
6. Signs each downloaded artifact with `--vault softhsm --require-real`.
7. Verifies each dual signature with the public keys.
8. Uploads signatures and a manifest.

## 12. Verification

Verification needs only public keys:

- LMS: `pyhsslms.HssLmsPublicKey(pub_path).verify(data, sig)`.
- ML-DSA: `openssl pkeyutl -verify -pubin`.

The verifier checks the artifact size, SHA-256, SHA-384, both signatures,
and the public key fingerprints recorded in the dual JSON. It rejects
placeholders. It reports every failing field.

## 13. Acceptance tests

| ID | Test |
|----|------|
| AX-RS-1 | LMS H5 key signs 32 distinct messages, each verifies, and the 33rd signature is refused. |
| AX-RS-2 | LMS ledger advances by one per signature and survives process restart. |
| AX-RS-3 | Restoring an older LMS key blob triggers burn or abort, never index reuse. |
| AX-RS-4 | ML-DSA-87 signs and verifies a file with OpenSSL 3.5. |
| AX-RS-5 | A one-bit artifact change fails both signature checks. |
| AX-RS-6 | SoftHSM seals and unseals blobs, rejects tampered blobs, and the AES key is not extractable. |
| AX-RS-7 | Sealed LMS and ML-DSA keys sign an artifact end to end through the vault. |
| AX-RS-8 | Missing backend exits 2 and writes no dual file. |
| AX-RS-9 | `--allow-placeholder` writes `real_signatures=false`; `--require-real` exits 3. |
| AX-RS-10 | Shamir 3-of-5 reconstructs from every 3-share subset and fails with 2 shares. |
| AX-RS-11 | Concurrent LMS signing is rejected by the lock. |
| AX-RS-12 | Version 1 dual JSON files verify; version 2 files round-trip. |

## 14. Dependencies

Pinned in `tooling/requirements-release-signing.txt` with SHA-256 hashes:

- `pyhsslms==2.0.1`
- `python-pkcs11==0.10.1`

System: `softhsm2 2.6.1` and OpenSSL 3.5.0 or newer. Optional fallback:
`liboqs-python==0.12.0`.

## 15. Residual risks

1. SoftHSM does not implement LMS or ML-DSA-87 as PKCS#11 mechanisms. The
   private keys enter process memory during signing.
2. A rollback of the SoftHSM token directory together with the key
   directory defeats the ledger. The recorded `lms_index` allows external
   detection.
3. The release host is a single point of failure. The token backup and
   Shamir shares are the recovery path.
4. Hardware PQC HSMs may ship in 2027. The PKCS#11 module path and token
   label are configurable, so migration does not change the blob format.
