---
name: pqc-brainkey-derivation
description: >
  Use when auditing PQ key derivation from brainkeys (Section 3.3,
  BSIP-138): HKDF-SHA-384(brainkey_bytes, salt=chain_id,
  info='BTS-PQ-v1' || varuint(account_index) || role) for role in
  {owner, active, memo}; L=32 for ML-DSA-87 keygen seed, L=64 for
  ML-KEM-1024 keygen seed; deterministic FIPS 203/204 keygen from seed;
  cross-repo golden fixtures verified identical across core/JS/Python by
  x/interop-matrix. Triggers: reviewing brainkey derivation code,
  test vectors, and the interop matrix results.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Brainkey Derivation Audit

## Overview

Brainkey-compatible derivation is the single most important UX decision in
the BTS-PQ-1 plan. FIPS 204 key generation is deterministic from a 32-byte
seed and FIPS 203 from a 64-byte seed, so PQ keys can be derived from the
existing 16-word brainkey via HKDF-SHA-384(brainkey_bytes, salt=chain_id,
info='BTS-PQ-v1' || varuint(account_index) || role) for role in
{owner, active, memo}. Users keep the same backup phrase they already have;
wallets derive, not re-back-up. This kills the lost-key failure mode that
dooms most migration campaigns: any user who can restore their wallet today
can migrate tomorrow. The exact bytewise construction, test vectors, and
cross-repo golden fixtures are specified in BSIP-138; the four
implementations MUST produce identical derived keys from identical
brainkeys, verified by the x/interop-matrix CI job.

Normative pseudocode (all repos implement identically):
  role_info = 'BTS-PQ-v1' || varuint(account_index) || role
  # role: 'owner' | 'active' | 'memo'
  mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id,
    info=role_info, L=32)
  mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed)  # deterministic
  mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id,
    info=role_info, L=64)
  (ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed)  # dk only for memo keys

## When to Use

- Auditing brainkey PQ derivation implementation in core/JS/Python
- Verifying HKDF-SHA-384 parameters (ikm, salt, info, L) match BSIP-138
- Checking role_info construction ('BTS-PQ-v1' || varuint(account_index) ||
  role)
- Confirming L=32 for ML-DSA seed and L=64 for ML-KEM seed
- Reviewing deterministic FIPS 203/204 keygen from seed
- Testing cross-repo golden fixture identity (interop matrix)
- Confirming no new backup phrase is required (users keep existing
  16-word brainkey)

Do NOT use for: the fc crypto primitive implementations themselves
(pqc-crypto-primitive-audit), or wallet file format (pqc-wallet-v2-audit).

## Rules (no exceptions)

1. **HKDF-SHA-384 is the KDF.** No substitution (no SHA-256 HKDF, no
   Argon2id for derivation — Argon2id is only for wallet password KDF).
2. **Salt is chain_id.** The chain_id is the HKDF salt, binding keys to
   the specific BitShares chain.
3. **info is role-specific.** 'BTS-PQ-v1' || varuint(account_index) ||
   role where role in {owner, active, memo}; no role reuse, no role
   collision.
4. **L=32 for ML-DSA-87, L=64 for ML-KEM-1024.** FIPS 204 needs a 32-byte
   seed; FIPS 203 needs a 64-byte seed.
5. **Deterministic keygen.** ML-DSA-87.KeyGen and ML-KEM-1024.KeyGen are
   deterministic from the derived seed (FIPS 203/204); no randomness
   injected at keygen time.
6. **Same brainkey, same keys.** Users keep the existing 16-word brainkey;
   no re-backup required; identical brainkey + chain_id + account_index +
   role yields identical keys across all four implementations.
7. **Cross-repo identity verified.** Core C++, bitshares-js,
   python-bitshares, and the BouncyCastle reference produce identical
   derived keys from identical inputs (x/interop-matrix CI job).
8. **BSIP-138 test vectors.** The exact bytewise construction and test
   vectors are normative in BSIP-138; implementations match them.

## Checklist (every item, in order)

1. **HKDF-SHA-384 used.** KDF is HKDF-SHA-384 in all four
   implementations; no substitute KDF on any derivation path.
2. **chain_id as salt.** The salt parameter is chain_id in every
   implementation.
3. **role_info construction.** info = 'BTS-PQ-v1' || varuint(account_index)
   || role; role in {owner, active, memo}; verified per role.
4. **Correct output lengths.** L=32 for ML-DSA-87 seed; L=64 for
   ML-KEM-1024 seed.
5. **Deterministic keygen.** No entropy added at keygen; same seed always
   yields same keypair.
6. **Role separation.** owner, active, and memo derive distinct keys; no
   role shares a seed with another.
7. **No re-backup.** Users keep the existing 16-word brainkey; documentation
   states no new backup phrase is required.
8. **Cross-repo golden fixtures.** build/fixtures/ contains brainkey
   derivation vectors; all four implementations match them byte-for-byte.
9. **Interop matrix green.** x/interop-matrix CI job confirms identical
   derived keys across core/JS/Python/reference.
10. **BSIP-138 alignment.** Implementation matches BSIP-138 normative
    pseudocode and test vectors.

## Output

```json
{"skill":"pqc-brainkey-derivation","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"BK-01","severity":"Critical|Important|Minor|Note","check":"hkdf-sha384|chain-id-salt|role-info|output-lengths|deterministic-keygen|role-separation|no-re-backup|golden-fixtures|interop-identity|bsip138-alignment","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["implementations not tested"]}
```

Severity: `Critical` = KDF not HKDF-SHA-384, salt not chain_id, wrong
output length (L≠32/64), non-deterministic keygen, role collision,
cross-repo derived-key mismatch. `Important` = role_info construction
off-by-spec, interop matrix not run, BSIP-138 test vectors not matched.
`Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- HKDF-SHA-256 or Argon2id used for brainkey derivation instead of
  HKDF-SHA-384.
- Salt is not chain_id.
- L=32 used for ML-KEM (should be 64) or L=64 for ML-DSA (should be 32).
- Randomness injected at keygen time.
- Two roles derive the same key from the same brainkey.
- Users told to create a new backup phrase.
- Core/JS/Python derived keys differ for the same brainkey.