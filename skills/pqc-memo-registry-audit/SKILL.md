---
name: pqc-memo-registry-audit
description: >
  Use when auditing the data-confidentiality memo path (Section 5): the
  post-hard-fork PQ memo variant (S-5) with ML-KEM-1024 encapsulation +
  AES-256-GCM + hybrid HKDF-SHA-384 combiner, and the no-fork interim PQ1
  memo format + key registry (Section 5.3, WP-C8, WP-J3, WP-P2). Triggers:
  reviewing memo_data variants, hybrid memo encode/decode, PQ1 magic-prefix
  format, registry custom_operation format, fingerprint display, and the
  key-substitution risk mitigations.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Memo and Registry Audit

## Overview

Every memo ever sent on BitShares is ciphertext on a public chain, encrypted
to a public key a CRQC can derive from chain data alone. Harvest-now-decrypt-
later is a present-tense fact about historical data; the migration controls
the exposure window of new data. Two layers: (1) post-hard-fork PQ memo
variant (S-5): version byte, sender ephemeral ML-KEM-1024 encapsulation key
(1568 B), ML-KEM-1024 ciphertext (1568 B) to recipient's published PQ memo
key, 12-byte AES-GCM nonce, ciphertext + 16-byte tag; shared secret =
HKDF-SHA-384(ss_classical || ss_pq, info = context binding both public keys
and both ciphertexts) during hybrid window; pure ss_pq after sunset; total
~1,677 B for an 80-byte payload vs 158 B today. (2) No-fork interim PQ1
format: magic prefix PQ1 inside the existing memo.message byte field;
recipient PQ memo keys discovered from a registry of custom_operation
entries signed by the account's active key; binding mitigations: fingerprint
display for out-of-band verification, witness-quorum countersignature option,
registry pruned and re-attested at the hard fork, whole mechanism retired at
sunset T.

## When to Use

- Auditing the PQ memo_data variant (S-5) layout and field sizes
- Reviewing hybrid memo encode/decode and HKDF-SHA-384 combiner context
- Checking PQ1 magic-prefix format inside memo.message
- Auditing the registry custom_operation format (account, PQ memo key,
  fingerprint, witness-quorum countersignatures)
- Reviewing fingerprint display for out-of-band verification
- Verifying key-substitution risk mitigations (Section 5.3, reviewer point 2)
- Testing JS/Python PQ1 memo round-trip against core fixtures (AX-J3, AX-P2,
  AX-J2 interop)

Do NOT use for: P2P transport (pqc-p2p-transport-audit), wallet v2 KDF
(pqc-wallet-v2-audit), or release signing (pqc-release-supply-chain).

## Rules (no exceptions)

1. **Hybrid combiner required during transition.** SP 800-56C / SP 800-227:
   classical leg (fresh ephemeral ECDH) + PQ leg (ML-KEM-1024), combined
   via HKDF-SHA-384 with context/info string binding both public keys and
   both ciphertexts. Prevents key-unknown-key-share and re-encapsulation
   attacks.
2. **Pure ss_pq after sunset.** The hybrid window is capped by governance;
   after sunset T the memo path uses pure ML-KEM-1024 shared secret.
3. **PQ1 interim reduces SNDL exposure, does not eliminate key-substitution
   risk.** Registry authenticity rests on pre-Q-day secp256k1 signatures;
   this must be documented, not hidden. Four binding mitigations are
   mandatory: fingerprint display, witness-quorum countersignature option,
   prune-and-re-attest at hard fork, retirement at sunset T.
4. **Historical memos get an honest advisory.** Pre-migration memos are
   considered eventually public; release notes, wallet UI, and documentation
   must state this; sensitive coordination moves to forward-secret PQ channels
   off-chain.
5. **Total ~1,677 B for 80-byte payload.** Size budget verified; fee impact
   accounted in BSIP-142.
6. **JS and Python produce identical derived keys.** Brainkey PQ derivation
   (HKDF-SHA-384, brainkey_bytes, salt=chain_id, info='BTS-PQ-v1' ||
   varuint(account_index) || role, L=32 for ML-DSA / L=64 for ML-KEM) is
   normative in BSIP-138; cross-repo golden fixtures verified by
   x/interop-matrix.

## Checklist (every item, in order)

### Post-hard-fork PQ memo (S-5)

1. **Memo variant layout.** Version byte; sender ephemeral ML-KEM-1024
   encapsulation key (1568 B, only when sender key not already published);
   ML-KEM-1024 ciphertext (1568 B) to recipient's published PQ memo key;
   12-byte AES-GCM nonce; ciphertext + 16-byte AES-GCM tag. Evidence:
   file:line of the variant struct and serializer.
2. **Hybrid shared secret.** HKDF-SHA-384(ss_classical || ss_pq, info =
   context binding both public keys and both ciphertexts, L = derived key
   length). Context byte layout normative in BSIP-139.
3. **Pure ss_pq after sunset.** Code path exists to drop the classical leg
   at governance-chosen sunset; hybrid leg compiled behind a fork-gated flag.
4. **Size budget.** ~1,677 B for 80-byte payload verified against serializer;
   fee impact reflected in BSIP-142 fee units (5 KBYTE units).

### No-fork interim PQ1 format + registry (Section 5.3)

5. **PQ1 magic prefix.** 'PQ1' prefix inside memo.message byte field;
   versioned PQ payload from S-5 follows; legacy wallets see opaque binary;
   upgraded wallets detect magic and decrypt. Consensus-neutral.
6. **Registry custom_operation format.** Fields: account id, PQ memo key,
   user-chosen fingerprint, optional witness-quorum countersignatures;
   signed by the account's active key. Evidence: file:line of the op struct.
7. **Registry indexer.** API exposing registry lookups (account -> PQ memo
   key + fingerprint); consumed by WP-C8 and client libraries.
8. **Fingerprint display.** Wallet UI shows the user-chosen fingerprint for
   out-of-band verification by high-value counterparties.
9. **Witness-quorum countersignature option.** Committee of reputable
   witnesses co-signs registry entries for institutional users.
10. **Prune and re-attest at hard fork.** Registry entries re-signed with the
    account's new PQ authority at the fork; stale entries pruned.
11. **Retirement at sunset T.** The entire interim mechanism is retired along
    with legacy signatures at sunset T.
12. **JS/Python PQ1 round-trip.** A JS wallet and a Python wallet both resolve
    the same account's registry entry and exchange a PQ1 memo on current
    mainnet rules with no fork (AX-J3, AX-P2, AX-J2).
13. **SNDL advisory text.** Release notes, wallet UI, and documentation state
    all pre-migration memos are eventually public; deliverable of WP-X1.

## Output

```json
{"skill":"pqc-memo-registry-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"MQ-01","severity":"Critical|Important|Minor|Note","check":"memo-layout|hybrid-combiner|pure-after-sunset|size-budget|pq1-prefix|registry-format|registry-indexer|fingerprint-display|witness-quorum|prune-reattest|sunset-retirement|js-python-roundtrip|sndl-advisory","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["transports not tested"]}
```

Severity: `Critical` = hybrid combiner missing context binding, PQ1 format
not consensus-neutral, registry not signed by active key, no fingerprint
display, JS/Python memo round-trip fails, historical memo advisory missing.
`Important` = witness-quorum option absent, prune/re-attest path not
specified, size budget unverified. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- HKDF-SHA-384 context does not bind both public keys and both ciphertexts.
- PQ1 magic prefix not detected by upgraded wallets.
- Registry entry not signed by the account's active key.
- No fingerprint display in wallet UI.
- JS wallet and Python wallet cannot exchange a PQ1 memo.
- Historical memos described as "protected" rather than "eventually public".