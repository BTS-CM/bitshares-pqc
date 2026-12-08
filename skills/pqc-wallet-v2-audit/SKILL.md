---
name: pqc-wallet-v2-audit
description: >
  Use when auditing wallet v2 (Plan Task 3.7): Argon2id tiers (light 64 MiB,
  high 256 MiB), account-bound salts, 80-bit entropy floor, independent
  entropy path, zeroization, and the single-seed risk statement.
  Triggers: reviewing wallet/wallet.cpp, fc/crypto/argon2id.cpp, and the
  brainkey derivation modules.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Wallet v2 Audit (BTS-PQ-1-A3 Aligned)

## Overview

Wallet v2 replaces the legacy single-pass SHA KDF with tiered Argon2id.
Light tier (64 MiB, t=3, p=1) for browser/low-value; high tier (256 MiB,
t=3, p=1) for high-value/protected profile. Account-bound salt:
`BTS-PQ-LIGHT/v1/<account>` or `BTS-PQ-HIGH/v1/<account>`. Entropy floor
80 bits for high tier. Independent entropy path available for brainkey
derivation. Zeroization on wallet lock.

This skill aligns with **Spec Sections 3.3, 4.8, 7.2** and **Plan Tasks 0.2, 3.7**.
It covers acceptance gates **AX-R0, AX-R21**.

## When to Use

- Auditing Argon2id parameters and tier selection
- Checking account-bound salt construction
- Verifying entropy floor enforcement (80 bits high tier)
- Reviewing independent entropy path for brainkey
- Checking zeroization on wallet lock/close

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), JS/Python
SDK wallet code (pqc-js-sdk-audit, pqc-python-sdk-audit), memo format
(pqc-memo-registry-audit).

## Rules (no exceptions)

1. **Two tiers, no single tier.** Light and high tiers with distinct
   parameters. Tier selected by wallet value or protected profile flag.

2. **Account-bound salt.** Salt = prefix || account_name. Prefix:
   `BTS-PQ-LIGHT/v1/` or `BTS-PQ-HIGH/v1/`. Same password + different
   account = different seed.

3. **Entropy floor.** High tier rejects passwords below 80 bits of entropy.
   Light tier warns but accepts (with logged warning).

4. **Independent entropy option.** Brainkey derivation can mix OS entropy
   with password (XOR or HKDF) to avoid single-seed compromise.

5. **Zeroization.** Wallet file encryption key zeroed on lock/close.
   Argon2id output buffer zeroed after use.

6. **Cross-language vectors.** Identical inputs (password, account, tier)
   produce identical seeds in C++, JS, Python. Vectors in
   docs/fixtures/kdf/argon2id_vectors.json.

7. **HKDF-SHA-384 for key derivation.** Not SHA-256, not SHA-512.
   HKDF-SHA-384 aligns with CNSA 2.0.

8. **AES-256-GCM for wallet file encryption.** Replaces legacy AES-CBC.

## Checklist (every item, in order)

### Argon2id Implementation

1. **Light tier parameters.** 64 MiB, time cost 3, parallelism 1.
   ~0.5s on target hardware. Evidence: fc/crypto/argon2id.cpp.
   **Plan Task 3.7**

2. **High tier parameters.** 256 MiB, time cost 3, parallelism 1.
   ~2s on target hardware. Evidence: fc/crypto/argon2id.cpp.
   **Plan Task 3.7**

3. **Account-bound salt construction.** `BTS-PQ-LIGHT/v1/<account>` and
   `BTS-PQ-HIGH/v1/<account>`. Test: `same_password_different_accounts_produce_different_seeds` passes.
   **Plan Task 3.7**

4. **Entropy floor enforcement.** High tier rejects < 80 bits. Light tier
   logs warning but accepts. Test: `weak_password_is_rejected_for_high_tier` passes.
   **Plan Task 3.7**

5. **OpenSSL backend does not throw.** Argon2id implementation works with
   OpenSSL 3.5. Test: `openssl_backend_does_not_throw` passes.
   **Plan Task 3.7**

### Key Derivation and Wallet

6. **HKDF-SHA-384 KDF.** Argon2id output -> HKDF-SHA-384 -> master seed.
   Evidence: wallet.cpp key derivation path.
   **Plan Task 3.7**

7. **Independent entropy path.** brainkey derivation mixes OS entropy
   (32 bytes) with password-derived seed via HKDF-SHA-384. Single-seed
   risk statement in security-target.md.
   **Plan Task 3.7**

8. **Wallet v2 file format.** Argon2id-encrypted master seed + version
   marker. Legacy wallet migration path documented.
   **Plan Task 3.7**

9. **Zeroization.** Master seed zeroed on wallet_lock. Argon2id output
   buffer zeroed after derive. Evidence: wallet.cpp lock path.
   **Plan Task 3.7**

### Cross-Language

10. **C++/JS/Python vector agreement.** Every vector in
    docs/fixtures/kdf/argon2id_vectors.json reproduced by all three.
    tooling/gen_kdf_vectors.py generates from same inputs.
    **Plan Task 3.7**

## Output

```json
{"skill":"pqc-wallet-v2-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"W2-01","severity":"Critical|Important|Minor|Note","check":"light-tier|high-tier|salt|entropy-floor|independent-entropy|zeroization|cross-language|hkdf|aes-gcm","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = single Argon2id tier, no entropy floor, no
account-bound salt, no zeroization, cross-language vectors disagree,
HKDF not SHA-384, AES-CBC used. `Important` = light tier params below
floor, independent entropy not available, OpenSSL throws. `Minor`/`Note`
= doc deltas.

## Red Flags — STOP and verify

- Only one Argon2id tier implemented.
- Salt not account-bound (same password = same seed for all accounts).
- High tier accepts < 80 bit entropy passwords.
- No independent entropy path for brainkey.
- Master seed not zeroed on wallet lock.
- Cross-language vectors generated from one language and copied.
- HKDF-SHA-256 or HKDF-SHA-512 used instead of HKDF-SHA-384.
- AES-CBC used for wallet file encryption.