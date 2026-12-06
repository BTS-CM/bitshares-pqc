---
name: pqc-wallet-v2-audit
description: >
  Use when auditing the wallet v2 format across cli_wallet, bitshares-js
  (IndexedDB), and python-bitshares (Section 7.2): AES-256-GCM with
  Argon2id password KDF (64 MiB, t=3, p=1, ~0.5 s on target hardware),
  versioned header, legacy-format import path, weak-KDF removal, RNG
  (SP 800-90A DRBG via OpenSSL/AWS-LC native, crypto.getRandomValues in
  browsers, secrets in Python), hedged randomness for ML-DSA signing, and
  no seed/nonce reuse across roles or algorithms. Triggers: reviewing
  wallet file formats, KDF parameters, RNG sources, and import/upgrade
  paths.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Wallet v2 Audit

## Overview

Wallet file format v2 across cli_wallet, bitshares-js (IndexedDB), and
python-bitshares: AES-256-GCM with Argon2id password KDF (memory-hard
parameters: at least 64 MiB, t=3, p=1, tuned for ~0.5 s on target
hardware), versioned header, legacy-format import path. The current weak
KDF (single/few SHA passes, 12-character minimum in the JS wallet) is a
Grover-discounted brute-force hole and is removed. RNG: SP 800-90A DRBG
via OpenSSL/AWS-LC in native code, crypto.getRandomValues in browsers,
secrets in Python; ML-DSA signing uses hedged randomness by default (FIPS
204 permits randomized signing with a fresh randomizer per signature,
which avoids the deterministic-nonce correlation risks that broke some
ML-DSA-embedded implementations); seeds and nonces are never reused across
roles or algorithms.

## When to Use

- Auditing wallet v2 format (AES-256-GCM + Argon2id) across all three
  clients
- Checking Argon2id parameters meet the documented floor
- Reviewing legacy v1 wallet import path
- Auditing RNG sources per client (native/OpenSSL/AWS-LC, browser,
  Python secrets)
- Verifying hedged randomness for ML-DSA signing
- Confirming no seed/nonce reuse across roles or algorithms
- Testing wallet v2 upgrade path from v1 fixtures

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), JS SDK
serialization (pqc-js-sdk-audit), or Python SDK (pqc-python-sdk-audit).

## Rules (no exceptions)

1. **AES-256-GCM encryption.** Wallet file encrypted with AES-256-GCM;
   no CBC, no checksum-only constructions.
2. **Argon2id KDF floor.** Memory-hard parameters: at least 64 MiB memory,
   t=3 iterations, p=1 parallelism, tuned for ~0.5 s on target hardware.
   Weak single/few-pass SHA KDF removed from all clients.
3. **Versioned header.** Wallet v2 carries a versioned header enabling
   format migration and rejection of weak formats.
4. **Legacy v1 import.** Import path exists from v1 wallet files; import
   does not weaken encryption (re-encrypts under v2 parameters).
5. **Explicit weak-password error.** Wallet creation/opening rejects
   weak passwords with an explicit error (replaces the JS 12-character
   minimum).
6. **RNG per client.** Native code: SP 800-90A DRBG via OpenSSL 3.5 or
   AWS-LC; browsers: crypto.getRandomValues; Python: secrets module.
   No custom PRNG implementations.
7. **Hedged ML-DSA signing.** Fresh randomizer per signature by default;
   deterministic signing never the default on consensus/high-value paths.
8. **No seed/nonce reuse.** Seeds and nonces are never reused across roles
   (owner/active/memo) or algorithms (ML-DSA/ML-KEM/legacy).

## Checklist (every item, in order)

1. **Wallet v2 format spec.** Versioned header; AES-256-GCM ciphertext;
   Argon2id parameters stored in header; evidence: file:line of the format
   struct in each client.
2. **Argon2id parameters enforced.** 64 MiB, t=3, p=1, ~0.5 s target;
   verified at wallet creation and on open; no client uses weaker params.
3. **Legacy v1 import.** Each client can import a v1 wallet file;
   imported keys re-encrypted under v2 parameters; import path tested
   against v1 fixtures.
4. **Weak-password error.** Explicit error on weak passwords at creation
   and open; no silent acceptance of short/weak passwords.
5. **RNG audit per client.** cli_wallet: OpenSSL/AWS-LC SP 800-90A DRBG;
   bitshares-js: crypto.getRandomValues; python-bitshares: secrets.
   No math.random() or custom PRNG on key/nonce generation paths.
6. **Hedged ML-DSA signing.** ML-DSA sign uses hedged randomness by
   default; deterministic mode gated behind an explicit opt-in with a
   security warning.
7. **No seed/nonce reuse audit.** Scan all key derivation and signing
   call sites; confirm unique seeds/nonces per role and algorithm.
8. **Wallet v2 upgrade path.** v1 -> v2 upgrade tested from fixtures in
   each client; Argon2id parameters enforce the documented floor.
9. **Cross-client consistency.** All three clients produce readable v2
   files; a v2 file created by one client opens in the others (where
   applicable).

## Output

```json
{"skill":"pqc-wallet-v2-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"WV-01","severity":"Critical|Important|Minor|Note","check":"aes-gcm|argon2id-floor|versioned-header|v1-import|weak-password-error|rng-per-client|hedged-signing|no-seed-reuse|upgrade-path|cross-client","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["clients not audited"]}
```

Severity: `Critical` = AES-256-GCM not used, Argon2id below floor,
weak-password accepted silently, custom PRNG on key generation,
deterministic ML-DSA signing as default. `Important` = legacy v1 import
missing, RNG source not documented per client, upgrade path untested.
`Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Wallet encrypted with AES-CBC or any non-AEAD construction.
- Argon2id memory below 64 MiB or iterations below t=3.
- Weak password accepted without explicit error.
- math.random() or a custom PRNG used for key/nonce generation.
- Deterministic ML-DSA signing as the default mode.
- No v1 -> v2 upgrade path tested.