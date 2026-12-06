# BSIP-144: Legacy Sunset T and Freeze/Recovery Policy

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Governance  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.4, 10.2

## Abstract

This BSIP specifies the legacy sunset T (target 2030) when legacy-only transactions are rejected, the freeze/recovery policy for unmigrated accounts, and the emergency sunset guard that can advance T rapidly.

## Motivation

secp256k1 is quantum-vulnerable and must eventually be disallowed. A hard fork that activates but wallets cannot sign is an outage, not a migration. Sunset activates on Gate G2 readiness, not a calendar date.

## Gate G2 — Legacy Sunset T (target 2030)

All of the following must pass:

| # | Criterion |
|---|-----------|
| (a) | ≥90% of active-account value migrated to PQ authorities (180-day balance activity) |
| (b) | Every major exchange/custodian integration PQ-capable |
| (c) | Sunset drill executed on testnet including freeze/recovery path |
| (d) | Governance vote passed with minimum participation threshold |
| (e) | Recovery mechanism staffed and published for users who miss the window |

## Freeze/Recovery Policy

After sunset T:

- **Unmigrated accounts cannot initiate transactions** — legacy-only signatures on new transactions are rejected
- **Recovery path:** Any owner demonstrating control via:
  1. Recovery process: signed legacy message verified by arbitration/committee path, OR
  2. Brainkey presented out-of-band through support channels (for wallet-provider accounts)
  can trigger a one-time assisted migration to PQ authorities

The policy is deliberately conservative — it is the most contentious element of the program. Final form is a governance decision recorded in this BSIP.

## Emergency Sunset Guard

A configurable rejection of legacy-only signatures at time T, disabled by default, enabled by governance. Can advance T rapidly in case of emergency (e.g., classical ECC break).

## Historical Blocks

Legacy blocks still verify against libsecp256k1 forever, or against PQ-signed checkpoints. secp256k1 verification of historical blocks is NEVER removed — replay must always work.

## Copyright

This document is licensed under the MIT license.
