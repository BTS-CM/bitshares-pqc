---
name: pqc-fee-economics
description: >
  Use when auditing fee and state economics (Section 4, BSIP-142): PQ
  signature data fee distinct from operation data fees, maximum_transaction_size
  raise, maximum_block_size raise with bandwidth DoS analysis, per-block
  signature-byte budget, migration-period fee rebate (refund of PQ data fee
  for account_migrate_pq and first N PQ transfers), state bloat mitigations
  (full keys default 7.78 GB per 1M accounts, hash-committed authorities
  opt-in at 96 MB per 1M accounts, SLH-DSA-256s escape hatch with fee
  premium, ML-DSA-65 cost tier), companion economics script
  scripts/pqc_economics.py (Appendix D) recomputed when parameters change,
  and memo size impact (158 B legacy to ~1,677 B pure / 1,743 B hybrid).
  Triggers: reviewing fee_schedule parameters, state size computations, and
  the economics script.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Fee and Economics Audit

## Overview

Section 4 computes all figures from FIPS 203/204 parameter sizes via the
companion script scripts/pqc_economics.py (Appendix D); the build agent
MUST NOT re-derive them by hand. ML-DSA-87 public keys are ~78.5x larger
than secp256k1 keys and signatures ~71.2x; that is a storage/bandwidth
problem, not a CPU problem (native ML-DSA verification is comparable to or
faster than ECDSA verification). Key figures: public key per authority 33 B
legacy vs 2,592 B PQ; signature per signer 65 B vs 4,627 B pure / 4,692 B
hybrid; per-account key state 99 B vs 7,776 B (99 MB vs 7.78 GB per 1M
accounts; hash-committed option 96 B per account / 96 MB per 1M);
single-sig transfer 265 B vs 4,827 B pure / 4,892 B hybrid; 2-of-3 multisig
330 B vs 9,454 B; throughput ceiling at 2 MB/3s blocks 2,638 vs 145 tx/s;
chain growth at 10 tx/s 0.08 vs 1.52 TB/yr; memo 158 B vs 1,677 B pure /
1,743 B hybrid; fee units 1 vs 5 KBYTE units; block signature 65 B vs
4,627/4,692 B (+131 MB/day at 28,800 blocks).

The BSIP-142 fee package: (a) PQ signature data fee distinct from operation
data fees, calibrated so a single-sig PQ transfer costs at most 2x a legacy
transfer during the migration incentive window and converges to cost-based
pricing after sunset; (b) maximum_transaction_size raised to accommodate
multisig PQ transactions (10-of-15 PQ authority needs ~50 KB); (c)
maximum_block_size raised conservatively with a bandwidth DoS analysis;
(d) per-block signature-byte budget so a block full of PQ transactions
cannot displace operation throughput entirely; (e) witness RAM/shared_memory
sizing guidance published; plus a migration-period fee rebate option.

State bloat mitigations (Section 4.3): (a) default full keys in authority
(simplest verification, highest state cost, 7.78 GB per 1M accounts —
recommended default for active authorities); (b) opt-in hash-committed
authorities (32-byte SHA-256 commitment; full key revealed in spending
transaction; state drops to 96 MB per 1M accounts at +2.6 KB per spend and
a reveal-window design); (c) escape hatch SLH-DSA-256s for cold owner keys
(64-byte keys, 29,792-byte signatures, non-CNSA, opt-in with fee warning,
not a recommended default); ML-DSA-65 remains in the variant registry as a
valid personal trade-off (1952-byte keys, 3309-byte signatures, NIST cat 3,
non-CNSA) but the chain default and all documentation examples use
ML-DSA-87.

## When to Use

- Auditing fee_schedule parameters (PQ signature data fee, operation data
  fees, fee units 1 vs 5 KBYTE)
- Reviewing maximum_transaction_size and maximum_block_size raises with
  DoS analysis
- Checking per-block signature-byte budget
- Verifying migration-period fee rebate (account_migrate_pq + first N PQ
  transfers)
- Auditing state bloat mitigations (full keys default, hash-committed
  opt-in, SLH-DSA escape hatch, ML-DSA-65 tier)
- Running scripts/pqc_economics.py and verifying Section 4 figures match
  the script output
- Confirming witness RAM/shared_memory sizing guidance published

Do NOT use for: crypto primitive implementations
(pqc-crypto-primitive-audit), protocol variants
(pqc-protocol-variant-audit), or memo format
(pqc-memo-registry-audit).

## Rules (no exceptions)

1. **Figures from the script.** All Section 4 numbers derive from
   scripts/pqc_economics.py; the build agent MUST NOT re-derive by hand;
   re-run the script when any parameter changes.
2. **PQ signature data fee distinct.** A separate fee line item from
   operation data fees; single-sig PQ transfer at most 2x legacy during
   migration window, converging to cost-based after sunset.
3. **Size limits raised.** maximum_transaction_size accommodates ~50 KB
   multisig PQ (10-of-15); maximum_block_size raised conservatively with
   bandwidth DoS analysis.
4. **Per-block signature-byte budget.** Prevents a PQ-full block from
   displacing operation throughput entirely.
5. **Fee rebate option.** Migration-period rebate of the PQ data fee for
   account_migrate_pq and the first N PQ transfers, offered as a governance
   option.
6. **State bloat default = full keys.** 7.78 GB per 1M accounts is the
   recommended default for active authorities; hash-committed is opt-in;
   SLH-DSA escape hatch is opt-in with fee warning, not a default.
7. **ML-DSA-87 is the documented default.** ML-DSA-65 remains in the
   variant registry but is not the chain default; all documentation
   examples use ML-DSA-87.
8. **Witness sizing guidance.** RAM/shared_memory sizing guidance published
   for witness nodes.

## Checklist (every item, in order)

1. **Economics script present.** scripts/pqc_economics.py encodes FIPS
   203/204/205 parameter sizes and computes every derived quantity.
2. **Section 4 figures match script.** Re-run the script; every quoted
   figure (key size, signature size, state per account, tx size, throughput,
   chain growth, memo size, fee units, block-signature growth) matches
   script output.
3. **PQ signature data fee configured.** Distinct from operation data fees;
   calibration documented (at most 2x legacy single-sig transfer during
   migration window).
4. **maximum_transaction_size raised.** Accommodates 10-of-15 PQ authority
   (~50 KB); change documented with rationale.
5. **maximum_block_size raised.** Conservative raise with bandwidth DoS
   analysis documented.
6. **Per-block signature-byte budget.** Configured; analysis shows PQ-full
   blocks cannot displace operation throughput entirely.
7. **Fee rebate option specified.** account_migrate_pq + first N PQ transfers
   rebate; governance option documented.
8. **State bloat mitigations specified.** Full keys default; hash-committed
   opt-in (32-byte commitment, +2.6 KB per spend, reveal-window design);
   SLH-DSA escape hatch with fee warning (not a default); ML-DSA-65 in
   registry (not default).
9. **ML-DSA-87 default confirmed.** Chain default and documentation
   examples use ML-DSA-87; ML-DSA-65 not presented as recommended.
10. **Witness sizing guidance published.** RAM/shared_memory guidance for
    witness nodes at PQ state sizes.

## Output

```json
{"skill":"pqc-fee-economics","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"FE-01","severity":"Critical|Important|Minor|Note","check":"script-source|figures-match|pq-data-fee|max-tx-size|max-block-size|signature-byte-budget|fee-rebate|state-bloat-mitigations|mldsa87-default|witness-sizing","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["figures not recomputed"]}
```

Severity: `Critical` = Section 4 figures not matching the script, PQ data
fee not distinct from operation data fees, no per-block signature-byte
budget, SLH-DSA or ML-DSA-65 presented as the default. `Important` =
size limits not raised for PQ multisig, fee rebate not specified, witness
sizing guidance not published. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- A Section 4 number hand-edited rather than script-generated.
- PQ signature data fee folded into operation data fees.
- No per-block signature-byte budget (PQ-full block could starve ops).
- SLH-DSA-256s or ML-DSA-65 documented as the recommended default.
- maximum_transaction_size too small for 10-of-15 PQ authority (~50 KB).