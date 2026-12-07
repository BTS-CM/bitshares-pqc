# WP-X4 Witness Drill Procedure

## Purpose

This procedure steps witnesses through rotating their block-signing keys from legacy secp256k1 keys to ML-DSA-87 post-quantum keys on the public testnet. It produces the evidence that at least 90 percent of active witnesses can operate PQ signing keys, which is required for Gate G1(c) and AX-X4.

## Prerequisites

- The witness runs the bitshares-core release candidate with WP-C0..C3 merged.
- The witness holds an active witness account on testnet.
- The witness has generated an ML-DSA-87 key pair using the node's PQ crypto module (WP-C1).
- The witness has pre-registered the PQ block-signing key with the chain before the rehearsal hard-fork block.

## Procedure

### Step 1: Generate the PQ block-signing key

The witness generates an ML-DSA-87 key pair. The public key is encoded with the BTSPQ prefix per the variant registry (BSIP-137). One key serves as the witness account owner key; the block-signing key signs blocks.

### Step 2: Pre-register the PQ key

The witness submits a key registration transaction signed by the current legacy active key. The registration binds the witness account to the ML-DSA-87 public key and takes effect at the rehearsal hard-fork block.

### Step 3: Rotate at the hard fork

At the designated rehearsal block, the witness node switches block signing to the ML-DSA-87 key. The witness produces blocks signed with the PQ key. Other witnesses and full nodes verify the PQ signatures against the pre-registered key.

### Step 4: Verify participation

The rehearsal coordinator counts witnesses that produced at least one PQ-signed block during the rehearsal window. Participation rate equals PQ-signing witnesses divided by active witnesses.

### Step 5: Revert or retain

After the rehearsal, witnesses either retain their PQ keys (the path to mainnet) or rotate back to legacy keys (the rollback path). The rollback path is rehearsed as part of Gate G1(f).

## Participation rule

A witness counts as participating when it produces at least one PQ-signed block that the testnet chain accepts during the rehearsal window. Missed blocks do not disqualify a witness. A witness that produces zero PQ-signed blocks does not count.

## Success criterion

At least 90 percent of active witnesses participate. Below 90 percent, the rehearsal is red and Gate G1(c) is not met.
