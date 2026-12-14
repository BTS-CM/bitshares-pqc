---
name: pqc-blocksize-tps-audit
description: >
  Audit the resource-allocation and economic impact of post-quantum
  cryptography on BitShares consensus: transaction size, block size,
  block time, transactions per second, witness CPU/RAM/SSD, and network
  traffic. Evaluates whether maximum_block_size, maximum_transaction_size,
  maximum_signature_data_size, and maximum_signature_count must change,
  and verifies the BSIP-142 measured performance table against computed
  PQ wire sizes. Does NOT cover fee *pricing* (see pqc-fee-economics).
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Skill: PQ Block Size / TPS Audit (BTS-PQ-1-A3 Aligned)

## Overview

Post-quantum keys and signatures are dramatically larger than secp256k1:
an ML-DSA-87 public key is 2,592 bytes (~78.5x the 33-byte secp256k1 key)
and an ML-DSA-87 signature is 4,627 bytes (~71.2x the 65-byte secp256k1
signature). A single-sig transfer grows from 265 B to 4,827 B (18.2x);
a 2-of-3 multisig from 330 B to 9,454 B (28.6x). At the legacy
2 MB / 3 s block ceiling (2,638 tx/s), the same block carries only ~145
PQ transactions (143 tx/s hybrid). Chain growth at 10 tx/s rises from
0.08 TB/yr to 1.52 TB/yr. Block signature grows from 65 B to 4,627 B
(+131 MB/day at 28,800 blocks).

This skill audits whether the code correctly accounts for PQ wire size
in block construction, whether `maximum_block_size` and
`maximum_transaction_size` are adequate for PQ transactions (a 10-of-15
PQ authority needs ~50 KB before other fields), whether the per-block
signature-bytes budget (`maximum_signature_data_size`) and count cap
(`maximum_signature_count`) are enforced, and whether the BSIP-142
measured performance table is present and accurate. It also evaluates
whether block size must change and produces actionable guidance on
hard-coded consensus constants.

This skill aligns with **Spec Section 4.1-4.2** and **Plan Tasks
1.5, 2.7, 4.4**. It covers acceptance gates **AX-R3, AX-R13**.

## When to Use

- Before declaring any feature branch complete that touches consensus,
  protocol types, or chain parameters
- After changing `chain_parameters.hpp`, `chain_parameters.cpp`,
  `db_block.cpp`, `pq_authorization.cpp`, `pq_signature.hpp`,
  `pq_key.hpp`, or `transaction.hpp`
- As a gate before mainnet activation (Gate G1)
- When evaluating whether block size must change for PQ

## Do NOT use for

- Core PQ crypto primitive correctness (use `pqc-crypto-primitive-audit`)
- JS/Python SDK serialization (use `pqc-js-sdk-audit`,
  `pqc-python-sdk-audit`)
- Fee *pricing* economics / price-per-kbyte (use `pqc-fee-economics`).
  This skill covers wire size and resource *capacity*, not fee *pricing*.

## Checklist (every item, in order)

### 0. Release notes updated (witness economic impact)

- [ ] Release notes document the PQ wire-size changes: transaction size growth (265 B → 4,827 B single-sig; 330 B → 9,454 B 2-of-3 multisig), block size implications, and any `maximum_block_size` / `maximum_transaction_size` changes.
- [ ] Release notes state the new PQ transaction throughput (e.g., ~145 tx/s PQ vs 2,638 tx/s legacy at 2 MB / 3 s blocks) and chain growth impact (0.08 TB/yr → 1.52 TB/yr at 10 tx/s).
- [ ] Release notes document any change to `maximum_block_size`, `maximum_transaction_size`, `maximum_signature_data_size`, or `maximum_signature_count` and the rationale.
- [ ] Release notes explicitly state the witness impact: hardware requirements (CPU/RAM/SSD), bandwidth increase, block validation time increase, and any action witnesses must take (key rotation, node upgrade, configuration change).
- [ ] Release notes state the expected orphan rate / missed block increase during the PQ transition due to larger block propagation times, and the witness operational cost of running PQ signing.
- [ ] Witnesses and node operators are instructed on the new block size / signature budget and any upgrade action required.

### 1. Block construction format (BSIP-142 Task 3.3/4.4)

- [ ] `database::_generate_block` packs pending block under
  `fc::raw::scoped_pq_format(serialization_format_for_block(
  block_num))` — the block's *own* format, not the ambient thread-local
  format.
- [ ] `database::_push_block` packs/unpacks under the block's own
  format via `database::serialization_format_for_block()`.
- [ ] `block_database::store` / `fetch_by_number` / `fetch_optional`
  pack/unpack under `format_for(block_header::num_from_id(id))` via the
  format provider wired at `database::open`.
- [ ] Block header `id()` / `digest()` is computed under the block's own
  format so the block id is stable regardless of ambient thread-local
  format.
- [ ] `is_pq_serialization_active()` is consulted for the dual-verifier
  gate and the format decision agrees with it (latch, emergency sunset,
  or hardfork time floor all lead to current format).

### 2. `maximum_block_size` adequate for PQ transactions

- [ ] `chain_parameters::ext` contains `maximum_block_size` and it is
  reflected in `FC_REFLECT(graphene::protocol::chain_parameters::ext, ...)`.
- [ ] `chain_parameters::get_maximum_block_size()` returns the value.
- [ ] Genesis parameters set `maximum_block_size` to a PQ-adequate
  value — not the legacy default if it is too small for a PQ block.
- [ ] A block containing a 10-of-15 PQ authority (~50 KB of signatures
  plus other fields) fits within `maximum_block_size`.
- [ ] `db_block.cpp::_apply_block` / `push_block` enforces
  `fc::raw::pack_size(next_block) <= maximum_block_size` for the
  PQ-packed block.

### 3. `maximum_transaction_size` adequate for PQ

- [ ] `chain_parameters::ext` contains `maximum_transaction_size` and
  it is reflected in `FC_REFLECT`.
- [ ] `chain_parameters::get_maximum_transaction_size()` returns the
  value.
- [ ] Genesis parameters set `maximum_transaction_size` to a PQ-adequate
  value — not the legacy default if it is too small for a PQ tx.
- [ ] `db_block.cpp::_apply_transaction` checks
  `trx.get_packed_size() <= maximum_transaction_size` *after* PQ packing
  (the packed size includes PQ signatures).
- [ ] A single-sig PQ transfer (4,827 B) and a 2-of-3 multisig PQ
  transaction (9,454 B) both fit within the limit.

### 4. `maximum_signature_data_size` per-block byte budget enforced

- [ ] `chain_parameters::ext` contains `maximum_signature_data_size`;
  `get_maximum_signature_data_size()` returns it.
- [ ] `pq_signature_store::add()` checks
  `_total_bytes + sig_bytes > _max_bytes` *before* appending
  (BSIP-142 Task 2.2).
- [ ] `block_header` / block packing accounts for `pq_gated` signature
  bytes within the block-level budget.
- [ ] Genesis default is adequate for a PQ block (not so small that a
  single PQ transaction exceeds the per-block signature budget).

### 5. `maximum_signature_count` count cap enforced

- [ ] `chain_parameters::ext` contains `maximum_signature_count`;
  `get_maximum_signature_count()` returns it.
- [ ] `pq_signature_store::add()` checks `_sigs.size() >= _max_count`
  *before* appending (BSIP-142 Task 2.2). Default 10,000.
- [ ] Rejected before any signature verification.

### 6. Cheap checks first in `pq_signature_store::add()`

- [ ] Order: count cap → byte budget → tag validity → exact length →
  duplicate key_ref → then signature verification.
- [ ] No `verify()` call before all cheap checks pass.
- [ ] `tag_ref_ok` / exact-size check runs before any crypto.

### 7. BSIP-142 measured performance table present and accurate

- [ ] Spec Section 4.1 contains a measured performance table with
  per-op wire bytes (legacy vs PQ vs hybrid), aggregate block
  validation at max block size, and chain growth per day at 10 tx/s.
- [ ] Table values match computed sizes:
  - ML-DSA-87 key 2,592 B (78.5x), ML-DSA-87 signature 4,627 B (71.2x)
  - Single-sig transfer 4,827 B (18.2x), 2-of-3 multisig 9,454 B (28.6x)
  - Block signature 4,627 B (+131 MB/day at 28,800 blocks)
  - Chain growth at 10 tx/s: 1.52 TB/yr (PQ) vs 0.08 TB/yr (legacy)
  - Throughput: legacy 2,638 tx/s; PQ 145 tx/s; hybrid 143 tx/s
- [ ] Table does *not* say merely "comparable to ECDSA" without numbers.

### 8. Block time / TPS accounting — TPS Decision Grid

**TPS Formula**: TPS = (block_size_bytes / avg_tx_size_bytes) / block_time_seconds

**PQ Average Transaction Sizes** (from BSIP-142):
- Single-sig transfer: 4,827 B
- 2-of-3 multisig: 9,454 B  
- Typical mix (70% single-sig, 30% multisig): ~6,200 B
- Conservative estimate for capacity planning: **6,200 B/tx**

| Block Size | 3 s | 4 s | 5 s | 6 s | 7 s | 8 s | 10 s |
|---|---|---|---|---|---|---|---|
| **2 MB** | **108 tx/s** | 81 tx/s | 65 tx/s | 54 tx/s | 46 tx/s | 40 tx/s | 32 tx/s |
| **3 MB** | 162 tx/s | 122 tx/s | 97 tx/s | 81 tx/s | 69 tx/s | 61 tx/s | 49 tx/s |
| **4 MB** | 216 tx/s | 162 tx/s | 130 tx/s | 108 tx/s | 93 tx/s | 81 tx/s | 65 tx/s |
| **5 MB** | 270 tx/s | 203 tx/s | 162 tx/s | 135 tx/s | 116 tx/s | 101 tx/s | 81 tx/s |
| **6 MB** | 324 tx/s | 243 tx/s | 194 tx/s | 162 tx/s | 139 tx/s | 122 tx/s | 97 tx/s |
| **8 MB** | **432 tx/s** | 324 tx/s | 259 tx/s | 216 tx/s | 185 tx/s | 162 tx/s | 130 tx/s |
| **10 MB** | 540 tx/s | 405 tx/s | 324 tx/s | 270 tx/s | 231 tx/s | 203 tx/s | 162 tx/s |
| **16 MB** | 864 tx/s | 648 tx/s | 518 tx/s | 432 tx/s | 370 tx/s | 324 tx/s | 259 tx/s |

*Calculations based on 6,200 B avg PQ transaction size. Legacy (secp256k1) at 2 MB / 3 s = 2,638 tx/s shown for reference.*

**Decision thresholds** (from BSIP-142 & propagation modeling):
- **Green zone**: propagation + verification < 1.0 s (33% of block time) — safe
- **Yellow zone**: 1.0–1.5 s (33–50%) — monitor orphan rate
- **Red zone**: > 1.5 s (>50%) — orphan rate rises, network penalizes slow witnesses

### Block Time Fairness Analysis: Is 3 s Still Fair with PQ?

- [ ] **Block propagation time**: at 2 MB / 3 s blocks, a 4,827 B PQ transaction adds ~4.6 KB of signature data. Propagation delay grows linearly with block size; at 2 MB blocks the propagation tail already consumes a meaningful fraction of the 3 s interval. PQ blocks increase propagation time by roughly 2.3x for signature-heavy blocks.
- [ ] **PQ signature verification**: ML-DSA-87 verification is comparable to or faster than ECDSA verification per signature, but a block full of PQ signatures (e.g., 4,827 B each) still increases total verification CPU time proportionally to signature byte count.
- [ ] If block propagation + verification + consensus overhead exceeds ~50% of the 3 s interval, orphan rate rises and the network effectively penalizes witnesses with slower hardware.
- [ ] **Decision**: If propagation + verification time exceeds ~1.5 s (50% of the 3 s interval), either (a) raise `maximum_block_size` to reduce blocks-per-second pressure, or (b) reduce block time further is NOT recommended — instead consider increasing block size to absorb more transactions per block and reduce the relative impact of fixed per-block overhead.
- [ ] If `maximum_block_size` is increased, recalculate: does the larger block fit within the 3 s propagation window? If not, the block time itself must increase (e.g., 3 s → 5 s or 6 s) to maintain acceptable orphan rates.
- [ ] Document the decision: either "3 s retained with `maximum_block_size` = X" or "block time increased to Y s with `maximum_block_size` = Z".

### 8b. Block Size / Block Time Decision Matrix

| Scenario | Block Size | Block Time | TPS (PQ) | Propagation Risk | Recommended? |
|---|---|---|---|---|---|
| **A: Status Quo** | 2 MB | 3 s | 108 tx/s | Medium | ❌ Too low TPS |
| **B: Max TPS at 3s** | 8 MB | 3 s | 432 tx/s | High | ⚠️ High orphan risk |
| **C: Balanced** | 4 MB | 3 s | 216 tx/s | Medium | ✅ **Recommended** |
| **D: Conservative** | 4 MB | 4 s | 162 tx/s | Low | ✅ Safe |
| **E: High Throughput** | 8 MB | 4 s | 324 tx/s | Medium-High | ⚠️ Needs testing |
| **F: Maximum Throughput** | 10 MB | 5 s | 540 tx/s | High | ⚠️ Needs testing |
| **G: Maximum Throughput** | 16 MB | 6 s | 864 tx/s | Very High | ❌ Not recommended |

**Recommendation**: Start with **4 MB / 3 s (216 tx/s)** as baseline. Monitor orphan rate for 30 days. If orphan rate < 1%, consider 6 MB / 3 s (162 tx/s) or 4 MB / 4 s (162 tx/s). Do not exceed 8 MB / 3 s without extensive testnet validation.

### 8b. Block Size / Block Time Decision Matrix


### 9. Authority membership / depth limits (PQ key counts per authority)

- [ ] `chain_parameters::ext` contains `maximum_authority_membership` and
  it is reflected in `FC_REFLECT`.
- [ ] `chain_parameters::get_maximum_authority_membership()` returns
  the value.
- [ ] Genesis parameters set `maximum_authority_membership` to a PQ-adequate
  value — PQ authorities carry more keys per account than legacy
  secp256k1 authorities.
- [ ] `chain_parameters::ext` contains `maximum_authority_depth` and
  it is reflected in `FC_REFLECT`.
- [ ] `chain_parameters::get_maximum_authority_depth()` returns the
  value.
- [ ] PQ authority structures (migration proposals, recovery paths,
  nested authorities) fit within the depth limit without
  truncation or truncation-induced security issues.

### 10. Witness / committee count limits (PQ key material per authority set)

- [ ] `chain_parameters::ext` contains `maximum_witness_count` and
  `maximum_committee_count` and they are reflected in `FC_REFLECT`.
- [ ] `chain_parameters::get_maximum_witness_count()` and
  `get_maximum_committee_count()` return the values.
- [ ] PQ witness keys and committee keys add key material per authority
  set; does the count limit still accommodate the required number of
  PQ-enabled witnesses / committee members?
- [ ] Genesis parameters set `maximum_witness_count` and
  `maximum_committee_count` to PQ-adequate values.

### 11. P2P KEM handshake sizes

- [ ] `graphene/net` P2P handshake: ML-KEM-1024 encapsulation
  (~1.5 KB ciphertext) is included in P2P handshake messages.
- [ ] `stcp_socket` / P2P transport layer handles the larger handshake
  messages without truncation or fragmentation errors.
- [ ] P2P handshake timeout is adequate for the larger KEM
  encapsulation (ML-KEM-1024 is larger than secp256k1 ECDH).
- [ ] P2P bandwidth impact of larger KEM handshakes is accounted for
  in node bandwidth planning.

### 12. Confidential operation sizes (PQ memo keys)

- [ ] `confidential` operations (blind transfers, confidential
  accounts) with PQ memo keys: memo key fields carry PQ public keys
  (2,592 B ML-DSA-87 vs 33 B secp256k1).
- [ ] `blind_transfer_operation`, `transfer_to_blind_operation`,
  `transfer_from_blind_operation`, and related ops accommodate PQ
  memo key sizes within transaction size limits.
- [ ] Range proof / commitment sizes for PQ-based commitments are
  accounted for in blind transfer size limits.
- [ ] `transfer_to_blind_operation` / `transfer_from_blind_operation`
  / `blind_transfer_operation` max sizes account for PQ memo keys.

### 13. State anchor / state hash size

- [ ] `state_anchor` computation accounts for PQ key authorities in
  state (larger state = more hashing per block).
- [ ] `compute_state_hash` / `compute_state_hash_for_block` handles
  PQ public keys in account authorities without excessive CPU cost.
- [ ] Witness node state hash computation time accounts for PQ
  authority state growth (7.78 GB per 1M accounts vs 99 MB legacy).
- [ ] State anchor size itself does not grow unboundedly with PQ key
  count.

### 14. `witness_pay_per_block`

- [ ] `chain_parameters::ext` contains `witness_pay_per_block` and it
  is reflected in `FC_REFLECT`.
- [ ] `chain_parameters::get_witness_pay_per_block()` returns the
  value.
- [ ] Witnesses verify more PQ signature data per block (4,627 B
  ML-DSA-87 signatures vs 65 B secp256k1 signatures).
- [ ] `witness_pay_per_block` is adequate to cover the additional
  verification CPU cost for PQ signatures.
- [ ] Genesis parameters set `witness_pay_per_block` to a PQ-adequate
  value.

## Output

```json
{
  "skill": "pqc-blocksize-tps-audit",
  "auditor_model": "<exact model string — mandatory, AGENTS.md §11>",
  "branch": "<branch>",
  "tip": "<commit>",
  "release_notes_updated": true|false,
  "release_notes_path": "<path or N/A>",
  "release_notes_cover_witness_impact": true|false,
  "findings": [
    {
      "id": "BS-01",
      "severity": "Critical|Important|Minor|Note",
      "check": "block-format|max-block-size|max-tx-size|sig-byte-budget|sig-count-cap|cheap-first|perf-table|block-time-tps|block-time-fairness|release-notes",
      "finding": "<description of the finding>",
      "file:line": "<location>",
      "remediation": "<specific fix>",
      "auto_fixable": true|false
    }
  ],
  "checklist": [
    { "item": "<N>", "status": "PASS|FAIL|SKIP", "evidence": "<file:line or command output>" }
  ],
  "baseline_commit": "<git rev-parse HEAD before>",
  "post_commit": "<git rev-parse HEAD after>",
  "timestamp": "<ISO 8601>"
}
```

## Severity definitions

- **Critical** = `maximum_block_size` or `maximum_transaction_size` too
  small for a PQ transaction (chain halts), `maximum_signature_data_size`
  missing or not enforced (block can be stuffed), block construction
  packs under the wrong format (block id mismatch on restart), BSIP-142
  performance table missing entirely, release notes missing release
  notes entirely or missing witness impact.
- **Important** = `maximum_signature_count` missing or not enforced
  before verify, cheap checks not first, block time / TPS not accounted,
  witness hardware sizing missing, perf table values not measured (say
  only "comparable to ECDSA"), release notes missing economic impact
  detail for witnesses.
- **Minor** = formatting-only diff, genesis default could be larger,
  witness hardware sizing guidance generic, citation missing.
- **Note** = informational observation, no code change required.

## Red Flags — STOP and verify

- `maximum_block_size` < ~60 KB — a 10-of-15 PQ authority signature
  block (~50 KB signatures plus other fields) will not fit.
- `maximum_transaction_size` < ~50 KB — a PQ transaction is rejected by
  `trx.get_packed_size() <= maximum_transaction_size` in `db_block.cpp`.
- Block construction packs under ambient thread-local format instead of
  per-block format — block id mismatch on restart / serve.
- `maximum_signature_data_size` missing or not enforced before
  `appendByteBuffer` — a block can be stuffed with PQ signatures.
- `maximum_signature_count` missing or not enforced before verify.
- `verify()` called before cheap checks (count, size, tag, length,
  duplicate key_ref).
- BSIP-142 performance table missing or says only "comparable to ECDSA".
- No witness hardware sizing guidance for PQ verification / storage.
- `maximum_block_size` unchanged from legacy default (2 MB) — at 2 MB /
  3 s, PQ throughput drops to ~145 tx/s from 2,638 tx/s.
- Block time (3 s) retained without re-evaluating propagation + PQ
  verification time: if propagation + verification exceeds ~1.5 s
  (50% of the 3 s interval), orphan rate rises and the network
  effectively penalizes witnesses with slower hardware.
- `maximum_authority_membership` unchanged — PQ authorities carry more
  keys per account; migrated accounts may exceed the legacy limit.
- `maximum_authority_depth` unchanged — nested PQ authority structures
  (migration proposals, recovery paths) may exceed the legacy depth limit.
- `maximum_witness_count` / `maximum_committee_count` unchanged — more
  PQ key material per witness/committee authority set may exceed the
  legacy count limit.
- P2P KEM handshake sizes not accounted for — ML-KEM-1024 encapsulation
  (~1.5 KB) in handshake messages not accommodated.
- Confidential operation sizes not accounted for — blind transfers with
  PQ memo keys may exceed transaction size limits.
- State anchor / state hash size not accounted for — PQ key authorities
  increase state size and witness hash computation time.
- `witness_pay_per_block` unchanged — witnesses verify more PQ
  signature data per block; witness pay may not cover the additional
  verification cost.
- Release notes missing: witnesses and node operators not informed of
  PQ transaction size growth, throughput impact, chain growth, or any
  required node / authority key upgrade action.

## Related skills

- `pqc-fee-economics` — fee *pricing* (price-per-kbyte), not wire size /
  capacity. This skill covers capacity; that skill covers price.
- `pqc-protocol-variant-audit` — core PQ type correctness, not wire size
  or block capacity.
- `pqc-js-sdk-audit`, `pqc-python-sdk-audit` — client SDKs, not
  consensus capacity.

## Governance Deliverable

See `GOVERNANCE.md` (workspace root) for the formal governance decision
document including the TPS decision grid, parameter change matrix, and
required sign-offs for mainnet activation.