# BTS-PQ-1 Task 4.3: Replay Doctrine Evidence

## Overview

This document defines the scope and results of mainnet log replay testing
for the BTS-PQ-1 hard fork. Replay testing verifies that the node software
produces byte-identical results when processing historical mainnet data,
ensuring that the post-quantum hard fork did not introduce consensus
divergence.

## Replay Scope

### Block Range

The replay covers the following block range:

| Parameter | Value |
|-----------|-------|
| Start Block | 1 (genesis) |
| End Block | Last block before hard fork activation |
| Total Blocks | To be determined during replay |
| Chain ID | BitShares mainnet chain ID |

### Node Configuration

| Parameter | Value |
|-----------|-------|
| Node Version | witness_node with BTS-PQ-1 hard fork |
| FC_PQ_IMPL | openssl |
| FC_PQ_REQUIRE_DUAL_VERIFIER | ON |
| Database | Fresh chainbase database |

### Coverage

The replay covers the following operation types:

| Operation Type | Covered | Notes |
|----------------|---------|-------|
| transfer | Yes | Legacy secp256k1 signatures |
| limit_order_create | Yes | Legacy secp256k1 signatures |
| account_create | Yes | Legacy secp256k1 signatures |
| account_update | Yes | Legacy secp256k1 signatures |
| committee_member_update_global_parameters | Yes | PQ parameter changes |
| account_migrate_pq | Yes | PQ key migration |
| unblind_to_pq_account_operation | Yes | Confidential to PQ migration |
| confidential operations | No | Deprecated, not in replay range |

### Consensus Checks

The following consensus checks are performed during replay:

1. **Block Header Validation**: Each block header is validated against
   the previous block, including block ID, timestamp, and witness
   signature.

2. **Transaction Validation**: Each transaction is validated against
   chain rules, including fee payment, authority checking, and
   expiration.

3. **PQ Signature Verification**: All PQ signatures (ML-DSA-87, SLH-DSA,
   hybrid) are verified using dual verifier (OpenSSL + secondary backend).

4. **State Hash Verification**: State hashes computed during replay are
   compared against the state hashes recorded in the mainnet log.

5. **Authority Classification**: Each authority is classified as
   classical_only, mixed, pq_only, or and_hybrid, and the Gate G2
   migration metric is computed.

## Gate G2 Metric

Gate G2 requires 90% of active-account value to be migrated to PQ
authorities before the hard fork sunset. The replay computes the
following metric:

```
G2 Metric = (pq_only_value + and_hybrid_value) / total_value
```

Where:
- `pq_only_value`: Value in accounts with only PQ key authorities
- `and_hybrid_value`: Value in accounts with both classical and PQ keys
- `total_value`: Total value across all accounts

## Replay Procedure

1. Obtain a recorded mainnet log from a witness node
2. Run `tooling/replay_mainnet_log.py --log <path>`
3. Verify that all events replay without errors
4. Verify that PQ transactions are valid
5. Verify that state hashes are consistent
6. Compute Gate G2 migration metric

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| All events replay without errors | Pending |
| PQ transactions are valid | Pending |
| State hashes are consistent | Pending |
| Gate G2 metric >= 90% | Pending |

## Evidence

Replay results are stored in `build/audit-round-<N>/replay-results.json`.

## Related Documents

- [BTS-PQ-1-A3 Repair Specification](../BTS-PQ-1-A3-Repair-Specification.md)
- [BTS-PQ-1-A3 Repair Implementation Plan](../superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md)
- [BSIP-141: Confidential Operations Deprecation](BSIP-141-confidential-ops-deprecation.md)
- [BSIP-144: Legacy Sunset](BSIP-144-legacy-sunset.md)
