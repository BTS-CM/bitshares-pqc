# WP-X4 Exchange Sandbox Window

## Purpose

This procedure lets exchanges and custodians test PQ deposit and withdrawal on the public testnet before mainnet activation. It produces the conformance evidence required by Gate G1(e): the exchange/custodian conformance suite passes for every listing that represents more than 1 percent of tracked volume.

## Scope

Every exchange or custodian listing that represents more than 1 percent of tracked testnet volume is in scope. Exchanges below that threshold may participate voluntarily.

## Prerequisites

- The exchange runs a bitshares-core testnet node with WP-C0..C3 merged.
- The exchange uses bitshares-js 3.x or python-bitshares 0.8 with PQ signing and PQ memos.
- The exchange has a testnet account with test funds.

## Procedure

### Step 1: Account migration

The exchange migrates its deposit account to PQ authorities using the account_migrate_pq operation. This establishes ML-DSA-87 owner and active keys for deposits.

### Step 2: PQ deposit test

A test sender deposits funds to the exchange using a PQ memo (ML-KEM-1024 plus AES-256-GCM). The exchange detects the deposit, parses the variant signature, and credits the test account.

### Step 3: PQ withdrawal test

The exchange initiates a withdrawal signed with its ML-DSA-87 active key. The withdrawal uses a PQ memo if the recipient has one registered in the PQ key registry (BSIP-140). The recipient receives the funds.

### Step 4: Conformance suite

The exchange runs the conformance test-suite runner (WP-P3 / WP-J3), which checks:

- deposit detection with PQ memo,
- withdrawal signing with ML-DSA-87,
- variant signature parsing,
- PQ memo encode and decode,
- error handling for key-not-found and fingerprint-mismatch.

### Step 5: Report results

The exchange submits its conformance results to the rehearsal coordinator. A listing passes when all conformance cases pass.

## Success criterion

Every listing above 1 percent of tracked volume passes the conformance suite. Any failure blocks Gate G1(e) and slips the fork date.

## Exit conditions

- Conformance results submitted for all in-scope listings.
- Failures triaged and either fixed or accepted as known issues with a remediation plan.
- The rehearsal coordinator declares the sandbox window complete.
