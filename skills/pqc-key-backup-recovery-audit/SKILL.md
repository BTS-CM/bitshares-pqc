---
name: pqc-key-backup-recovery-audit
description: >
  Use when auditing PQC key backup and recovery across cli_wallet,
  bitshares-js, and python-bitshares (Section 3.3, BSIP-138, WP-P0): the
  16-word brainkey as the single recovery root for ML-DSA-87 and ML-KEM-1024
  keys derived via HKDF-SHA-384, backup verification, end-to-end restore
  from backup fixtures, no-re-backup migration, wallet v2 encryption of key
  material at rest, and the lost-key advisory. Triggers: reviewing backup
  phrase generation, recovery procedures, restore tests, and user-facing
  backup documentation.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Key Backup and Recovery Audit

## Overview

PQC migration depends on backup. BitShares users keep the same 16-word
brainkey they already back up; ML-DSA-87 and ML-KEM-1024 keys derive
deterministically from that brainkey via HKDF-SHA-384 (BSIP-138), so any
user who can restore their wallet today can migrate tomorrow. This skill
audits the backup root, the recovery procedure, end-to-end restore tests,
wallet v2 encryption of key material at rest, and the honest lost-key
advisory: loss of the backup phrase means loss of funds, and documentation
must say so.

## When to Use

- Auditing backup phrase generation (16-word brainkey) for PQ migration
- Verifying no re-backup requirement (users keep the existing phrase)
- Checking PQ key recovery reproduces identical keys from the brainkey
- Reviewing backup verification (restore-to-verify) in each client
- Testing end-to-end recovery from backup fixtures in cli_wallet,
  bitshares-js, and python-bitshares
- Confirming wallet v2 encrypts PQ key material at rest (AES-256-GCM plus
  Argon2id)
- Confirming no logging or transmission of the backup phrase or derived keys
- Reviewing cross-client restore consistency
- Reviewing user-facing recovery documentation and lost-key advisory

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), wallet
file format (pqc-wallet-v2-audit), or brainkey derivation parameters
(pqc-brainkey-derivation). Those skills cover the mechanics; this skill
covers the backup and recovery procedure around them.

## Rules (no exceptions)

1. **The 16-word brainkey is the single recovery root.** PQ keys derive from
   it deterministically; no separate PQ backup phrase is created.
2. **No re-backup required.** Users keep the existing brainkey; migration
   does not ask users to generate or store a new backup.
3. **Recovery reproduces identical keys.** Restoring from the backed-up
   brainkey yields the same ML-DSA-87 and ML-KEM-1024 keys on every client
   (HKDF-SHA-384, BSIP-138, verified by x/interop-matrix).
4. **Wallet v2 encrypts key material at rest.** No PQ private key, seed, or
   derived material is written unencrypted to disk.
5. **No logging or transmission.** Code paths never log or transmit the
   backup phrase or any derived PQ key material.
6. **End-to-end restore tested.** Each client restores a wallet from backup
   fixtures and confirms the derived PQ keys match.
7. **Lost-key advisory is honest.** Documentation states plainly that loss of
   the backup phrase means loss of funds; no softening language.
8. **Cross-client restore consistency.** A backup from one client restores in
   the others where applicable.

## Checklist (every item, in order)

1. **Backup phrase generation.** The 16-word brainkey generation path is
   unchanged for PQ migration; evidence: file:line in each client.
2. **No re-backup requirement.** Documentation and UI state users keep the
   existing brainkey; no new PQ backup phrase is created; evidence: file:line.
3. **Recovery reproduces identical keys.** Restoring the backed-up brainkey
   yields identical ML-DSA-87 public keys and ML-KEM-1024 encapsulation
   keys across core/JS/Python; verified against x/interop-matrix golden
   fixtures.
4. **Backup verification flow.** Each client offers a restore-to-verify or
   backup-check operation; tested against backup fixtures.
5. **End-to-end recovery test.** cli_wallet, bitshares-js, and
   python-bitshares each restore a wallet from backup fixtures and confirm
   the derived PQ keys match the originals.
6. **No unencrypted key material on disk.** PQ private keys, seeds, and
   derived material are encrypted under wallet v2 (AES-256-GCM plus Argon2id);
   no plaintext key material written to disk.
7. **No logging or transmission.** Scan call sites; the backup phrase and
   derived PQ keys never appear in logs, telemetry, or network traffic.
8. **Cross-client restore consistency.** A backup created by one client
   restores in the others where applicable; mismatch is a finding.
9. **Recovery documentation.** User-facing docs cover backup, restore, and
   what to do if the backup phrase is lost.
10. **Lost-key advisory.** Docs state plainly that loss of the backup phrase
    means loss of funds; no language implying recovery is possible without it.

## Output

```json
{"skill":"pqc-key-backup-recovery-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"BR-01","severity":"Critical|Important|Minor|Note","check":"backup-phrase|no-re-backup|recovery-identical-keys|backup-verify|end-to-end-recovery|no-unencrypted-keys|no-logging|cross-client-restore|recovery-docs|lost-key-advisory","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["clients not tested"]}
```

Severity: `Critical` = brainkey not the recovery root, no end-to-end restore
test, unencrypted PQ key material on disk, backup phrase or derived keys
logged or transmitted, cross-client restore broken, lost-key advisory
missing or softened. `Important` = backup verification missing, recovery
documentation missing, re-backup required. `Minor`/`Note` = doc deltas.

## Rationalizations (RED baseline 2026-12-07)

| Excuse | Reality |
|--------|---------|
| "The wallet file is encrypted, so backups are safe" | Encryption at rest does not recover a lost device; the backup phrase is the only recovery root. |
| "Users can re-derive PQ keys from the brainkey" | True only if the brainkey is backed up and verified; an unverified backup is no backup. |
| "Recovery is the user's responsibility" | The wallet must provide a tested, documented restore path; shifting all risk to users is a migration failure mode. |
| "Testnet recovery worked once" | One successful restore is not a procedure; each client needs a repeatable end-to-end test from fixtures. |

## Red Flags — STOP and verify

- No 16-word brainkey backup path for PQ keys.
- Users told to create a new backup phrase for PQ migration.
- PQ private keys written unencrypted to disk.
- Backup phrase or derived keys logged or transmitted.
- No end-to-end restore test from backup fixtures.
- Lost-key advisory missing or implying recovery without the phrase.

**All of these mean: key backup and recovery is NOT addressed. Produce the evidence or NO_GO.**
