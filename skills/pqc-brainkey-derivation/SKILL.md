---
name: pqc-brainkey-derivation
description: >
  Use when auditing HKDF-SHA-384 brainkey derivation (Section 3.3,
  Plan Tasks 0.2, 3.7): tiered Argon2id, account-bound salts, 80-bit
  entropy floor, independent entropy path, and the single-seed risk
  statement. Triggers: reviewing fc/crypto/argon2id.cpp, wallet/wallet.cpp,
  bitsharesbase/pq/brainkey.py, and the brainkey modules.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Brainkey Derivation Audit (BTS-PQ-1-A3 Aligned)

## Overview

Brainkey derivation is the root of all user keys. The legacy single-pass
SHA-512 KDF is replaced by tiered Argon2id with HKDF-SHA-384. Light tier
(64 MiB) for browser/low-value; high tier (256 MiB) for high-value/protected
profile. Account-bound salt prevents rainbow tables. 80-bit entropy floor
for high tier. Independent entropy option avoids single-seed compromise.

This skill aligns with **Spec Sections 3.3, 4.8, 7.2** and **Plan Tasks 0.2, 3.7**.
It covers acceptance gates **AX-R0, AX-R21**.

## When to Use

- Verifying Argon2id parameters per tier
- Checking account-bound salt construction
- Auditing entropy floor enforcement
- Reviewing independent entropy path
- Checking HKDF-SHA-384 (not SHA-256 or SHA-512)

Do NOT use for: wallet v2 file encryption (pqc-wallet-v2-audit), JS/Python
SDK brainkey (pqc-js-sdk-audit, pqc-python-sdk-audit).

## Rules (no exceptions)

1. **Two tiers, distinct parameters.** Light: 64 MiB, t=3, p=1. High:
   256 MiB, t=3, p=1. No single tier.

2. **Account-bound salt.** Salt = `BTS-PQ-LIGHT/v1/<account>` or
   `BTS-PQ-HIGH/v1/<account>`. Same password + different account =
   different seed.

3. **Entropy floor 80 bits.** High tier rejects passwords below 80 bits
   of entropy. Light tier warns but accepts (logged warning).

4. **Independent entropy option.** Brainkey = HKDF-SHA-384(Argon2id(seed)
   || OS_entropy(32 bytes)). Avoids single-seed compromise where brainkey
   theft = all keys compromised.

5. **HKDF-SHA-384 mandatory.** Not HKDF-SHA-256, not HKDF-SHA-512.
   CNSA 2.0 alignment.

6. **Cross-language vectors.** Identical (password, account, tier)
   produce identical seeds in C++, JS, Python. Vectors in
   docs/fixtures/kdf/argon2id_vectors.json.

7. **Single-seed risk statement.** Published in security-target.md:
   "A single brainkey compromises all derived keys. The independent
   entropy option mitigates this."

## Checklist (every item, in order)

### Core Implementation

1. **Light tier parameters.** 64 MiB, t=3, p=1. Evidence:
   fc/crypto/argon2id.hpp, fc/crypto/argon2id.cpp.
   **Plan Task 3.7**

2. **High tier parameters.** 256 MiB, t=3, p=1. Evidence:
   fc/crypto/argon2id.hpp, fc/crypto/argon2id.cpp.
   **Plan Task 3.7**

3. **Account-bound salt.** Prefix `BTS-PQ-LIGHT/v1/` or
   `BTS-PQ-HIGH/v1/` concatenated with account name. Test:
   `same_password_different_accounts_produce_different_seeds` passes.
   **Plan Task 3.7**

4. **Entropy floor.** High tier rejects < 80 bits. Light tier logs
   warning. Test: `weak_password_is_rejected_for_high_tier` passes.
   **Plan Task 3.7**

5. **HKDF-SHA-384.** Argon2id output -> HKDF-SHA-384 -> master seed.
   Not SHA-256, not SHA-512. Evidence: wallet.cpp derivation path.
   **Plan Task 3.7**

### Independent Entropy and Risk

6. **Independent entropy path.** OS entropy (32 bytes) mixed with
   password-derived seed via HKDF-SHA-384. Available for brainkey
   derivation. Evidence: wallet.cpp brainkey path.
   **Plan Task 3.7**

7. **Single-seed risk statement.** In security-target.md: "A single
   brainkey compromises all derived keys. The independent entropy
   option mitigates this." Not a footnote.
   **Plan Task 0.7**

### Cross-Language

8. **C++/JS/Python vector agreement.** Every vector in
   docs/fixtures/kdf/argon2id_vectors.json reproduced by all three.
   tooling/gen_kdf_vectors.py generates from same inputs.
   **Plan Task 3.7**

## Output

```json
{"skill":"pqc-brainkey-derivation","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"BK-01","severity":"Critical|Important|Minor|Note","check":"light-tier|high-tier|salt|entropy-floor|hkdf-sha384|independent-entropy|risk-statement|cross-language","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = single tier, no account-bound salt, no entropy
floor, HKDF not SHA-384, no independent entropy, no risk statement.
`Important` = light tier params below floor, cross-language vectors
disagree. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Only one Argon2id tier implemented.
- Salt not account-bound (same password = same seed for all accounts).
- High tier accepts < 80 bit entropy passwords.
- HKDF-SHA-256 or HKDF-SHA-512 used instead of HKDF-SHA-384.
- No independent entropy path for brainkey.
- Single-seed risk not stated in security-target.md.
- Cross-language vectors generated from one language and copied.