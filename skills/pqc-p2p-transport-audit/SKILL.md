---
name: pqc-p2p-transport-audit
description: >
  Use when auditing the P2P network protocol replacement (WP-C4, Section
  7.1): Noise-pattern handshake with hybrid KEM, ML-DSA-87 node identity
  keys, ephemeral X25519 shares, ML-KEM-1024 encapsulation combined with
  X25519 through HKDF-SHA-384, AES-256-GCM record layer with rekey,
  downgrade protection via transcript-signed negotiation, message-id
  range 5000-5099 for pre-PQ node compatibility. Triggers: reviewing the
  P2P handshake implementation, node identity key management, and
  mixed-version mesh behavior.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC P2P Transport Audit

## Overview

The current graphene P2P handshake is ephemeral secp256k1 ECDH deriving
an AES-256-CBC key with a city_hash_128 IV, and it is unauthenticated: a
network-level adversary can MITM gossip today. The replacement is a
Noise-pattern handshake with a hybrid KEM: each node generates an
ML-DSA-87 identity key (node_id) plus an ephemeral X25519 share; key
material is ML-KEM-1024 encapsulation to the peer's static PQ key
combined with the X25519 exchange through HKDF-SHA-384; the record layer
is AES-256-GCM with sequence-number nonces; both sides authenticate via
ML-DSA signatures over the transcript, giving downgrade protection; the
connection rekeys on volume/timeout limits. Negotiation uses the 5000-5099
message-id range so pre-PQ nodes ignore the extensions and keep gossiping
until the fork.

## When to Use

- Auditing the Noise-pattern hybrid-KEM handshake implementation
- Reviewing ML-DSA-87 node identity key generation and storage
- Checking ML-KEM-1024 encapsulation to peer static PQ key
- Verifying AES-256-GCM record layer with sequence-number nonces and rekey
- Auditing downgrade protection (transcript-signed negotiation)
- Testing mixed-version mesh: pre-PQ nodes stay in gossip until fork
- Fuzzing the handshake parser

Do NOT use for: TLS/RPC/WebSocket (pqc-release-supply-chain covers certs;
transport security is Section 8), wallet crypto (pqc-wallet-v2-audit),
or memo crypto (pqc-memo-registry-audit).

## Rules (no exceptions)

1. **Hybrid KEM construction.** ML-KEM-1024 encaps to peer static PQ key
   combined with ephemeral X25519 exchange via HKDF-SHA-384 per SP 800-56C
   / SP 800-227 combiner rules. Context binds both public keys and both
   ciphertexts.
2. **Node identity is ML-DSA-87.** Each node's long-term identity key is
   ML-DSA-87; ephemeral X25519 provides forward secrecy for the classical
   leg during transition.
3. **Record layer is AES-256-GCM.** Sequence-number nonces; rekey on
   volume/timeout limits. No CBC, no city_hash IV anywhere in the PQ
   handshake.
4. **Authentication via ML-DSA signatures over transcript.** Both sides
   sign the full handshake transcript; downgrade attempts fail closed.
5. **Pre-PQ compatibility.** Message-ids 5000-5099 are reserved; old nodes
   ignore unknown types in this range and keep gossiping until the fork.
   Graceful upgrade, no forced disconnect of legacy peers pre-fork.
6. **Fuzz target.** Handshake parser fuzzed to 1M iterations clean.

## Checklist (every item, in order)

1. **Message-id allocation.** 5000-5099 range allocated for PQ handshake
   and negotiation; no collision with existing graphene message ids.
2. **Hybrid-KEM authenticated handshake.** ML-DSA-87 node identities;
   ephemeral X25519 share; ML-KEM-1024 encaps to peer static PQ key;
   HKDF-SHA-384 combiner with context binding.
3. **AES-GCM record layer with rekey.** Sequence-number nonces; rekey
   triggers on volume and timeout thresholds documented and tested.
4. **Downgrade protection.** Transcript-signed negotiation; MITM injection
   attempt fails closed (verified by test).
5. **Old-node compatibility.** Pre-PQ nodes remain in gossip; unknown
   5000-5099 message types ignored; no forced disconnect pre-fork.
6. **Mixed-version mesh test.** 20-node mesh with mixed PQ/pre-PQ nodes
   runs 24 h without desync.
7. **Handshake fuzzing.** 1M iterations clean; no parser crashes or
   state desync.

## Output

```json
{"skill":"pqc-p2p-transport-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"P2P-01","severity":"Critical|Important|Minor|Note","check":"message-ids|hybrid-kem|node-identity|record-layer|downgrade-protection|old-node-compat|mesh-24h|fuzz-1m","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["transports not tested"]}
```

Severity: `Critical` = unauthenticated handshake, CBC/city_hash in PQ path,
no downgrade protection, forced disconnect of legacy peers, mesh desync.
`Important` = rekey thresholds not tested, fuzz below 1M iterations,
context binding missing from combiner. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- city_hash_128 used as IV or KDF input in the PQ handshake.
- Handshake unauthenticated (no ML-DSA transcript signatures).
- MITM injection test not performed or does not fail closed.
- Pre-PQ nodes forcibly disconnected before the fork.
- Mixed-version mesh test shorter than 24 h or fewer than 20 nodes.
- Handshake fuzz below 1M iterations.