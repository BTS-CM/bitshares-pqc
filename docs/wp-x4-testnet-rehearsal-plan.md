# WP-X4 Testnet Rehearsal Plan

## Purpose

This plan defines the public testnet hard-fork rehearsal for BTS-PQ-1. The rehearsal exercises every moving part of the fork before mainnet activation: the witness key rotation drill, the emergency sunset-guard exercise, the replay benchmark, and the exchange sandbox window. It is the evidence gate for AX-X4 and a prerequisite for Gate G1.

## Scope

### Hard fork block

The rehearsal activates the BTS-PQ-1 hard fork on the public testnet at a designated block height. The fork introduces:

- ML-DSA-87 block-signing keys for witnesses
- ML-KEM-1024 plus AES-256-GCM PQ memo format
- Variant key and signature types (S-1/S-2 static_variants)
- account_migrate_pq operation
- Emergency sunset guard (disabled by default)

### Witnesses

All active testnet witnesses are invited. Success requires at least 90 percent of active witnesses to participate, meaning they rotate to PQ signing keys and produce PQ-signed blocks during the rehearsal window.

### Exchanges

Every exchange or custodian listing that represents more than 1 percent of tracked testnet volume is invited to the sandbox window. This matches Gate G1(e). The remaining exchanges observe the sandbox results.

## Components

1. Witness drill — rotate witness block-signing keys to ML-DSA-87 PQ keys (see docs/wp-x4-witness-drill-procedure.md).
2. Emergency sunset-guard exercise — test the guard mechanism without changing any account state (see docs/wp-x4-sunset-guard-drill.md).
3. Replay benchmark — measure PQ block processing time against the legacy baseline (see section 4).
4. Exchange sandbox window — exchanges test PQ deposit and withdrawal on testnet (see docs/wp-x4-exchange-sandbox.md).

## Replay benchmark methodology

### Baseline measurement

Run the legacy secp256k1 testnet chain and replay a fixed block range of 10,000 blocks. Record:

- total replay time in seconds,
- blocks per second,
- milliseconds per block,
- signature verification time per block,
- peak memory usage in MiB.

This is the legacy baseline. Run twice and take the median. Discard runs where cache state differs between runs.

### PQ measurement

Run the rehearsal testnet with PQ signatures and replay the same 10,000-block range. Record the same metrics. The block range uses PQ-signed blocks produced during the witness drill.

### Comparison

Compute the replay ratio:

    PQ replay time / legacy replay time

The rehearsal passes the replay benchmark when the ratio is at most 2.0, meaning PQ block processing is within 2x of the legacy baseline. If the ratio exceeds 2.0, the rehearsal is red and the bottleneck (signature verification, serialization, or memory) is recorded for repair before any retry.

### Environment

Both runs use the same hardware, the same node binary configuration except for the signature scheme, and the same block range. This isolates the PQ signature cost as the only variable.

## Roles

- Rehearsal coordinator: schedules blocks, publishes the rehearsal calendar, declares pass or fail.
- Witnesses: generate PQ keys, pre-register them, rotate signing keys, produce blocks.
- Exchange operators: run a testnet node, run the conformance suite, complete deposit and withdrawal tests.
- Block explorers: render PQ transactions on testnet. Gate G1(d) requires at least two independent explorers.
- Audit subagents: read-only evidence collection, no commits, per the culture rule.

## Success criteria and exit conditions

All of the following must pass before the rehearsal is declared green:

| # | Criterion | Source |
|---|-----------|--------|
| 1 | At least 90 percent of active witnesses participate in the key rotation drill | Section 9.5, AX-X4 |
| 2 | No unresolved consensus failures during the rehearsal window | Section 9.5 |
| 3 | PQ replay ratio at most 2.0 against the legacy baseline | Section 9.5 |
| 4 | Emergency sunset-guard exercise completes without changing account state | BSIP-144, Gate G2(c) |
| 5 | Every exchange listing above 1 percent of tracked volume passes the conformance suite | Gate G1(e) |
| 6 | At least two independent block explorers render PQ transactions | Gate G1(d) |
| 7 | Emergency rollback plan rehearsed and documented | Gate G1(f) |

If any criterion fails, the rehearsal is red. The fork date slips with it, per Section 10.2. A red rehearsal blocks Gate G1 and mainnet activation.

Exit conditions: the rehearsal coordinator declares green or red in writing, records the evidence in build/evidence/, and either clears the way for Gate G1 or files repair items to FIXME.md.

## Timeline

Weeks 9-10 per Section 9.5. Exact dates are set by the rehearsal coordinator once bitshares-js 3.x and python-bitshares 0.8 each complete 30 days of testnet use (Gate G1(b)).

Day 0: Rehearsal start. Witnesses pre-register PQ block-signing keys. Explorers begin rendering PQ transactions.
Day 1-2: Witness drill — key rotation and PQ block production.
Day 3: Replay benchmark run.
Day 4: Emergency sunset-guard exercise.
Day 5-6: Exchange sandbox window.
Day 7: Results review, rollback rehearsal sign-off, pass or fail declaration.

## Checklist

- [ ] Testnet running bitshares-core release candidate with WP-C0..C3 merged
- [ ] bitshares-js 3.x and python-bitshares 0.8 with 30 days testnet use
- [ ] Witness PQ key pre-registration open
- [ ] Witness drill executed with at least 90 percent participation
- [ ] Replay benchmark ratio at most 2.0 against legacy baseline
- [ ] Sunset-guard exercise completed without state change
- [ ] Exchange conformance suite passing for all listings above 1 percent of tracked volume
- [ ] Two block explorers rendering PQ transactions
- [ ] Rollback plan rehearsed
- [ ] Rehearsal declared green or red, evidence recorded in build/evidence/
