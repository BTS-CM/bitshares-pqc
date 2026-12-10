# BSIP-145: Canonical State Hash and Post-Quantum History Anchor

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.9, 4.10  
**Acceptance Gate:** AX-R10  

## Abstract

This BSIP defines a canonical state hash for the BitShares blockchain and a post-quantum history anchor committed in block headers. The state hash enables snapshot-based sync for new nodes; the history anchor binds the post-quantum chain to its history without requiring full replay.

## Motivation

A new node joining the post-quantum network must verify the chain's integrity without replaying every PQ-signed block. A canonical state hash computed identically by two independent implementations (C++ core and Python reference) provides this guarantee. The history anchor, emitted in the first PQ-signed block after activation, commits the state hash to the chain, bounding sync time and preventing history rewriting attacks.

## Specification

### State Hash Definition

`database::compute_state_hash()` computes a SHA-256 digest over all persistent state objects in deterministic order:

1. **Protocol space (1.x.x) first**, then **implementation space (2.x.x)**
2. Within each space: objects ordered by **object type ID**, then by **object ID**
3. **Excluded objects** (from BSIP-145 exclusion table): history objects, undo logs, transient caches, witness vote snapshots, price feeds older than maintenance interval

The hash is computed by serializing each object with `fc::raw::pack` under `pq_format::current` and feeding the bytes to a SHA-256 accumulator.

### History Anchor

`signed_block_header` gains a gated field (appended last in reflection):

```cpp
fc::pq_gated<state_anchor_ext> state_anchor;
```

Where `state_anchor_ext` contains:

```cpp
struct state_anchor_ext {
    fc::sha256 state_hash;        // compute_state_hash() at this block
    uint32_t block_num;           // block number of this anchor
    fc::time_point_sec timestamp; // block timestamp
};
```

**Emission rule:** The first PQ-signed block at least 10 minutes after `pq_serialization_active` latch emits the anchor. Subsequent blocks may optionally include it.

### Independent Reference Implementation

A Python reference implementation (`tooling/state_hash_reference.py`) computes the identical state hash over an exported snapshot. The acceptance gate AX-R10 requires the C++ and Python implementations to agree on the hash for a mainnet snapshot.

### Snapshot-based Sync

A new node can:
1. Download a state snapshot (serialized objects + state_hash + anchor block)
2. Verify the state_hash matches the anchor in the chain
3. Verify the anchor block is reachable from the current head
4. Continue sync from the snapshot block

This bounds new-node sync time and prevents an attacker from serving a malicious state snapshot.

## Backward Compatibility

- The `state_anchor` field is gated: emits zero bytes in legacy format
- Historical blocks have no anchor; anchor verification applies only post-activation
- Replay of pre-activation blocks is unchanged

## Test Vectors

Golden state hash values for the mainnet snapshot at block 35,000,000 are published in the test fixtures. AX-R10 passes when:
1. C++ `compute_state_hash()` matches Python reference
2. A node syncing from snapshot + anchor reaches the same head as full replay
3. A corrupted state is rejected by hash mismatch

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Task 3.3: Canonical State Hash and History Anchor).

### Implementation status: IMPLEMENTED

### Code locations

- `database::compute_state_hash()` — canonical state hash over protocol and implementation space objects
- `signed_block_header::state_anchor` — gated PQ field emitted after activation
- `tooling/state_hash_reference.py` — independent Python reference implementation

## Copyright

This document is licensed under the MIT license.