---
name: pqc-key-backup-recovery-audit
description: >
  Use when auditing key backup and recovery (Section 3.3, Plan Task 2.6):
  brainkey as recovery root, address authority inventory and migration,
  migration irreversibility, and post-sunset recovery rules. Triggers:
  reviewing wallet/wallet.cpp, chain/account_evaluator.cpp, and the
  account_migrate_pq evaluator.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Key Backup & Recovery Audit (BTS-PQ-1-A3 Aligned)

## Overview

Key backup and recovery is the last line of defense. The brainkey (with
independent entropy option) is the recovery root. Address authorities
are inventoried and explicitly migrated (not silently dropped). Post-
sunset recovery accepts no classical signature evidence.

This skill aligns with **Spec Sections 3.3, 4.12, 4.15** and **Plan Task 2.6**.
It covers acceptance gates **AX-R12, AX-R15**.

## When to Use

- Verifying address authority refusal in account_migrate_pq
- Checking migration preserves weights/thresholds when flag true
- Auditing brainkey as recovery root with independent entropy
- Validating post-sunset recovery rules (no classical proof of possession)

Do NOT use for: brainkey derivation (pqc-brainkey-derivation), wallet v2
(pqc-wallet-v2-audit), memo format (pqc-memo-registry-audit).

## Rules (no exceptions)

1. **Address authority inventory.** Before migration, every account with
   non-empty address_auths is identified. Migration refuses unless
   `migrate_address_auths=true`.

2. **Explicit migration only.** When `migrate_address_auths=true`, the
   evaluator requires every address in the current authority to equal
   the derived address of some key in the replacement authority's
   `key_auths`. The replacement `address_auths` must be empty. Weights
   and threshold come from the replacement authority.

3. **No silent drop.** `migrate_address_auths` defaults to `false`.
   Silent drop of address authority = theft path.

4. **Brainkey is recovery root.** All keys derivable from brainkey.
   Independent entropy option available (OS entropy mixed via HKDF-SHA-384).

5. **Post-sunset recovery: no classical proof of possession.** After
   sunset T, recovery evidence must be unrelated to secp256k1. The
   deadline binds whether or not the owner acted.

6. **Migration irreversibility.** Once PQ authorities installed,
   migration flag monotonic. No evaluator clears PQ authorities back to
   legacy.

## Checklist (every item, in order)

### Address Authority Migration

1. **Inventory identifies all address_auths.** Before migration, scan
   all accounts for non-empty address_auths. Test:
   `account_with_address_authority_is_refused` passes when flag false.
   **Plan Task 2.6**

2. **Refusal when flag false.** account_migrate_pq with
   `migrate_address_auths=false` rejects with
   `pq_migration_address_auths_present`. Test: same as above.
   **Plan Task 2.6**

3. **Migration preserves weights and thresholds.** When flag true,
   evaluator requires each address = derived address of some key in
   replacement `key_auths`. Replacement `address_auths` empty. Weights
   and threshold from replacement. Test:
   `address_migration_preserves_weight_and_threshold` passes.
   **Plan Task 2.6**

4. **Co-signer warning tested.** Address authority typically used for
   co-signer. Migration must preserve co-signer requirement. Test:
   `signature_from_the_address_co_signer_is_still_required_after_migration`
   passes.
   **Plan Task 2.6**

### Brainkey Recovery

5. **Brainkey derives all keys.** Master seed -> HKDF-SHA-384 -> all
   child keys (owner, active, memo, PQ). Evidence: wallet.cpp.
   **Plan Task 3.7**

6. **Independent entropy option.** OS entropy (32 bytes) mixed with
   password-derived seed via HKDF-SHA-384. Evidence: wallet.cpp
   brainkey path.
   **Plan Task 3.7**

7. **Single-seed risk stated.** security-target.md: "A single brainkey
   compromises all derived keys. The independent entropy option mitigates
   this."
   **Plan Task 0.7**

### Post-Sunset Recovery

8. **No classical proof of possession after sunset.** Recovery evaluator
   rejects classical signature as evidence after deadline. Evidence:
   account_evaluator.cpp recovery path.
   **Plan Task 5.1 (Phase 5)**

9. **Deadline binds regardless of action.** Migration deadline parameter
   settable years ahead. Post-deadline, classical-only recipient refused.
   Evidence: chain_parameters, transfer evaluator.
   **Plan Task 5.1 (Phase 5)**

## Output

```json
{"skill":"pqc-key-backup-recovery-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"KR-01","severity":"Critical|Important|Minor|Note","check":"address-inventory|refusal|migration-preserves|cosigner|brainkey-root|independent-entropy|risk-statement|post-sunset|deadline","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = silent address authority drop, migrate_address_auths
defaults true, post-sunset accepts classical proof, brainkey not recovery
root. `Important` = co-signer not preserved, independent entropy not
available, deadline not settable. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- address_auths silently dropped in migration (migrate_address_auths not checked).
- migrate_address_auths defaults to true.
- Migration doesn't require address = derived address of replacement key.
- Replacement authority still has address_auths after migration.
- Post-sunset recovery accepts classical signature as evidence.
- Brainkey derivation doesn't use HKDF-SHA-384.
- Independent entropy path not implemented.