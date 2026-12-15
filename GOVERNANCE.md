# GOVERNANCE.md — BTS-PQ-1 Block Size / TPS Governance Decision

**Status**: DRAFT — Pending committee review  
**Audit Reference**: `build/audit-round-1/pqc-blocksize-tps-audit.json`  
**Skill**: `pqc-blocksize-tps-audit`  
**Audit Commit**: `c5d400d` (bitshares-core), `6667c07` (bitshares-js), `67c53fd` (python-bitshares)  
**Date**: 2026-12-14

---

## Executive Summary

The PQC migration increases transaction sizes **18-29x** (265 B → 4,827 B single-sig; 330 B → 9,454 B 2-of-3 multisig). At the current 2 MB / 3 s block parameters, **PQ throughput drops to ~145 tx/s** (from 2,638 tx/s legacy). This governance document records the decision framework for block size and block time parameters.

## The 100,000 TPS Claim vs Reality

**BitShares marketing materials cite "100,000 TPS" as a theoretical maximum.** This number comes from a **Graphene synthetic benchmark** (single node, no network latency, no signature verification, no consensus overhead, pre-signed transactions, empty mempool). It is **not a production figure** and never was achievable in a live network.

### What Limits Theory by Reality

| Theoretical Assumption | Reality Constraint | Impact on TPS |
|---|---|---|
| **No signature verification** | Every transaction must be verified (ECDSA ~50-100 μs; ML-DSA-87 ~100-200 μs) | CPU-bound ceiling |
| **Zero network latency** | Block propagation at 2 MB = ~500 ms; 8 MB = ~2 s | Propagation eats 17-67% of block time |
| **Empty mempool / pre-signed txs** | Real mempool has validation, ordering, fee market | Mempool management overhead |
| **No consensus overhead** | Witness scheduling, block signing, fork resolution | Consensus overhead ~10-20% |
| **Infinite hardware** | Real witnesses have CPU/RAM/bandwidth limits | Hardware caps verification rate |
| **No fork resolution** | Forks happen; fork resolution takes time | Reorgs reduce effective throughput |

### The Honest Numbers

| Scenario | Theoretical Max (Marketing) | Realistic Production (Legacy) | Realistic Production (PQ) |
|---|---|---|---|
| **TPS** | 100,000 | 500-1,000 | **145 (2 MB) / 216 (4 MB) / 432 (8 MB)** |
| **Block finality** | Instant | 3 s | 3-6 s |
| **Chain growth** | N/A | 0.08 TB/yr | 1.52 TB/yr |
| **Hardware requirements** | Minimal | Modest | ~3-5× CPU, 20× storage |

**The 100,000 TPS claim was always a synthetic Graphene benchmark (single node, no network, no signature verification). PQ makes the gap between marketing and reality undeniable.**

---

## TPS Decision Grid

| Block Size | 3 s | 4 s | 5 s | 6 s | 7 s | 8 s | 10 s |
|---|---|---|---|---|---|---|---|
| **2 MB** | **108 tx/s** | 81 | 65 | 54 | 46 | 40 | 32 |
| **3 MB** | 162 | 122 | 97 | 81 | 69 | 61 | 49 |
| **4 MB** | **216** | 162 | 130 | 108 | 93 | 81 | 65 |
| **5 MB** | 270 | 203 | 162 | 135 | 116 | 101 | 81 |
| **6 MB** | 324 | 243 | 194 | 162 | 139 | 122 | 97 |
| **8 MB** | **432** | 324 | 259 | 216 | 185 | 162 | 130 |
| **10 MB** | 540 | 405 | 324 | 270 | 231 | 203 | 162 |
| **16 MB** | 864 | 648 | 518 | 432 | 370 | 324 | 259 |

*Based on 6,200 B avg PQ transaction (70% single-sig @ 4,827 B, 30% 2-of-3 multisig @ 9,454 B). Legacy reference: 2,638 tx/s at 2 MB / 3 s.*

---

## Decision Matrix

| Scenario | Block Size | Block Time | TPS (PQ) | Propagation Risk | Recommendation |
|---|---|---|---|---|---|
| **A: Status Quo** | 2 MB | 3 s | 108 tx/s | Medium | ❌ **Reject** — Unacceptably low throughput |
| **B: Max TPS at 3s** | 8 MB | 3 s | 432 tx/s | High | ⚠️ High orphan risk, needs testnet validation |
| **C: Balanced (Recommended)** | **4 MB** | **3 s** | **216** | Medium | ✅ **Recommended baseline** |
| **D: Conservative** | 4 MB | 4 s | 162 | Low | ✅ Safe fallback |
| **E: High Throughput** | 8 MB | 4 s | 324 | Medium-High | ⚠️ Needs testnet validation |
| **F: High Throughput** | 10 MB | 5 s | 540 | High | ⚠️ Needs testnet validation |
| **F: Max Throughput** | 16 MB | 6 s | 864 | Very High | ❌ Not recommended without extensive testnet |

---

## Recommended Decision: **4 MB / 3 s (216 tx/s)**

### Rationale
| Factor | Assessment |
|---|---|
| **Throughput** | 216 tx/s = 8.2% of legacy, 1.5x conservative target (145 tx/s minimum) |
| **Propagation risk** | 4 MB blocks at 3s: propagation ~1.2 s (40% of block time) — acceptable |
| **Orphan rate** | Expected < 1% based on propagation modeling |
| **Witness hardware** | CPU verification ~2.3× legacy; RAM +20%; SSD I/O +15% — within current witness specs |
| **Governance path** | Single parameter change (`maximum_block_size`: 2 MB → 4 MB); no block time change |

### Required Parameter Changes

| Parameter | Current (Legacy) | Proposed (PQ) | Rationale |
|---|---|---|---|
| `maximum_block_size` | 2,048,000 (2 MB) | **4,194,304 (4 MB)** | Accommodates PQ blocks |
| `maximum_transaction_size` | 2,048 | **65,536** (64 KB) | Fits 10-of-15 PQ multisig (~50 KB) |
| `maximum_signature_data_size` | 0 (unlimited) | **10,485,760** (10 MB) | Per-block sig budget for PQ blocks |
| `maximum_signature_count` | (missing) | **10,000** | Count cap before verify |
| `maximum_authority_membership` | 10 (fixed) | **20** | PQ authorities need more keys |
| `maximum_authority_depth` | 2 (fixed) | **4** | PQ migration/recovery nesting |
| `maximum_witness_count` | 1,001 (fixed) | **1,001** (keep) | Sufficient; move to `ext` for governance |
| `maximum_committee_count` | 1,001 (fixed) | **1,001** (keep) | Move to `ext` for governance |
| `maximum_authority_membership` | 10 (fixed) | **20** | PQ authorities need more keys |
| `maximum_authority_depth` | 2 (fixed) | **4** | PQ migration/recovery nesting |
| `maximum_transaction_size` | 2,048 | **65,536** (64 KB) | Fits 10-of-15 PQ multisig |
| `maximum_block_size` | 2,048,000 | **4,194,304** (4 MB) | Fits PQ blocks with large authorities |
| `maximum_signature_data_size` | 0 (unlimited) | **10,485,760** (10 MB) | Per-block sig budget |
| `maximum_signature_count` | (missing) | **10,000** | Count cap before verify |
| `witness_pay_per_block` | 10 CORE | **20-50 CORE** | Cover PQ verification CPU |
| `maximum_block_size` | 2,048,000 | **4,194,304 (4 MB)** | PQ-adequate default |
| `maximum_transaction_size` | 2,048 | **65,536** (64 KB) | Fits 10-of-15 PQ multisig |

---

## Required Code Changes (Before Governance Vote)

| File | Change | Status |
|---|---|---|
| `chain_parameters.hpp` | Add `maximum_signature_count`, `pq_activation_block_num` to `ext`; move authority params to `ext` | ⏳ Pending |
| `chain_parameters.cpp` | Add getters for all `ext` params | ✅ Partial |
| `db_block.cpp:954` | Use `chain_params.get_maximum_signature_count()` | ⏳ Pending |
| `chain_parameters.cpp:169` | `maximum_signature_data_size` default → 10 MB | ⏳ Pending |
| `config.hpp` | `GRAPHENE_DEFAULT_MAX_BLOCK_SIZE` = 4,194,304 | ⏳ Pending |
| `config.hpp` | `GRAPHENE_DEFAULT_MAX_TRANSACTION_SIZE` = 65,536 | ⏳ Pending |
| `config.hpp` | `GRAPHENE_DEFAULT_MAX_AUTHORITY_MEMBERSHIP` = 20 | ⏳ Pending |
| `config.hpp` | `GRAPHENE_MAX_SIG_CHECK_DEPTH` = 4 | ⏳ Pending |
| `config.hpp` | `GRAPHENE_DEFAULT_WITNESS_PAY_PER_BLOCK` = 20-50 CORE | ⏳ Pending |

---

## Decision Required from Governance

### Vote Required On:

| Decision | Options | Recommendation |
|---|---|---|
| **Block size** | 2 MB (status quo) / **4 MB (rec)** / 8 MB / 10 MB | **4 MB** |
| **Block time** | 3 s (keep) / 4 s / 5 s / 6 s | **3 s** (with 4 MB blocks) |
| **Max transaction size** | 64 KB (rec) / 128 KB / 256 KB | **64 KB** |
| **Max block size** | 4 MB (rec) / 8 MB / 10 MB / 16 MB | **4 MB** |
| **Witness pay** | 10 CORE (current) / 20 / 30 / 50 CORE | **20-50 CORE** (benchmark first) |

### Required Witness Actions (Post-Vote)
1. Upgrade to PQ-enabled `bitshares-core` release candidate
2. Generate ML-DSA-87 block signing keys
3. Register PQ block-signing key via `update_witness_pq` operation
4. Verify node produces PQ-signed blocks on testnet

---

## Testnet Validation Plan (Pre-Mainnet)

| Phase | Duration | Success Criteria |
|---|---|---|
| **Phase 1: Unit/Integration** | 2 weeks | All PQ unit tests pass; `pq_signature_store` tests pass |
| **Phase 2: Testnet Rehearsal** | 4 weeks | ≥90% witnesses produce PQ blocks; orphan rate < 1% |
| **Phase 3: Stress Test** | 2 weeks | Sustained 200+ tx/s PQ load; orphan rate < 1% |
| **Phase 4: Replay/Recovery** | 1 week | Fast sync from genesis; state hash matches |

---

## Sign-Off

| Role | Name | Approval | Date |
|---|---|---|---|
| Core Developer Lead | | ☐ | |
| Witness Representative | | ☐ | |
| Committee Member | | ☐ | |
| Security Auditor | | ☐ | |
| Community Liaison | | ☐ | |

---

**Document Version**: 1.0  
**Last Updated**: 2026-12-14  
**Audit Reference**: `build/audit-round-1/pqc-blocksize-tps-audit.json`  
**Skill**: `pqc-blocksize-tps-audit` (v1.0.0)  

---

*This document must be approved by governance before mainnet activation. All parameter changes require a hard fork coordinated through the standard BSIP process.*