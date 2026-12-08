---
name: pqc-p2p-transport-audit
description: >
  Use when auditing the P2P Noise handshake and hybrid KEM (Section 7.1,
  Plan Task 3.2): bidirectional ML-KEM-1024, explicit downgrade refusal,
  transcript signature, and the hello_message field order restoration.
  Triggers: reviewing net/stcp_socket.cpp, net/node.cpp, net/core_messages.cpp,
  and the handshake state machine.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC P2P Transport Audit (BTS-PQ-1-A3 Aligned)

## Overview

The P2P transport must be quantum-resistant before the hard fork. The v2
handshake adds bidirectional ML-KEM-1024 encapsulation to the classical
ECDH, with both shared secrets ordered lexicographically and combined via
HKDF-SHA-384. Legacy peers are refused only when `pq_required=true`;
otherwise they stay peered. The hello_message restores upstream field order
with PQ data in user_data.

This skill aligns with **Spec Section 7.1** and **Plan Tasks 1.6, 3.2**.
It covers acceptance gates **AX-R11**.

## When to Use

- Reviewing stcp_socket.cpp handshake state machine
- Auditing bidirectional ML-KEM encapsulation (initiator + responder)
- Checking transcript signature binds both directions
- Verifying hello_message field order (PQ data in user_data only)
- Checking downgrade refusal with pq_required config

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), memo
format (pqc-memo-registry-audit), protocol variant types
(pqc-protocol-variant-audit).

## Rules (no exceptions)

1. **Bidirectional KEM.** Both peers encapsulate to each other's PQ memo
   key. One-directional KEM allows passive attacker with later long-term
   key to decrypt all recorded sessions.

2. **Lexicographic secret ordering.** The two shared secrets (ECDH, ss_i2r,
   ss_r2i) are ordered by the lexicographic order of the two public keys,
   not by arrival order. Both sides must compute identical transcript.

3. **Transcript signature.** The handshake transcript is signed by both
   peers' PQ signing keys. Signature verification is mandatory in v2.

4. **Downgrade is explicit, not silent.** `pq_required` config: when true
   and peer cannot do v2, connection closed with
   pq_required_but_peer_is_legacy error. No silent fallback to classical.

5. **hello_message restores upstream order.** Fields: user_agent,
   core_protocol_version, inbound_address, inbound_port, outbound_port,
   node_public_key, signed_shared_secret (fc::ecc::compact_signature),
   chain_id, user_data. PQ data (pq_version, pq_memo_key, pq_kem_ephemeral,
   pq_transcript_sig) goes in user_data map. No variant in the middle.

6. **Format fingerprint in hello.** user_data["pq_format"] carries
   "legacy" or "pq1". Peer with different fingerprint and pq_required=true
   rejected with pq_format_mismatch.

7. **No hard-coded sizes.** ML-KEM ciphertext 1568 B, shared secret 32 B.
   Sizes from variant registry.

## Checklist (every item, in order)

### Handshake State Machine

1. **Version negotiation.** v1 frame stays byte-identical. v2 frame starts
   with version byte that v1 never emits in that position. v2 peer seeing
   no version byte treats peer as v1. Evidence: stcp_socket.cpp handshake
   logic.
   **Plan Task 3.2**

2. **Initiator encapsulates to responder key.** Reads responder's
   PQ memo key from user_data["pq_memo_key"] in hello. Encapsulates with
   ML-KEM-1024. Sends ciphertext.
   **Plan Task 3.2**

3. **Responder encapsulates to initiator key.** Reads initiator's PQ memo
   key from hello user_data. Encapsulates with ML-KEM-1024. Sends ciphertext.
   **Plan Task 3.2**

4. **Both derive identical key.** HKDF-SHA-384 over (ECDH_secret || ss_i2r
   || ss_r2i) with transcript_hash as salt, info "BTS-PQ-P2P/v1".
   Secrets ordered by lexicographic public key bytes. Test:
   `both_peers_derive_the_same_key` passes.
   **Plan Task 3.2**

5. **Direction order doesn't matter.** Swap initiator/responder roles;
   derived key identical. Test: `direction_order_does_not_matter` passes.
   **Plan Task 3.2**

### Downgrade and Legacy Compatibility

6. **Legacy peer stays connected when pq_required=false.** Test:
   `legacy_peer_stays_connected_when_pq_not_required` passes.
   **Plan Task 3.2**

7. **Legacy peer refused when pq_required=true.** Test:
   `legacy_peer_is_refused_when_pq_required` passes.
   **Plan Task 3.2**

8. **Format fingerprint mismatch is explicit.** Peer with different
   user_data["pq_format"] and pq_required=true rejected with
   pq_format_mismatch, not unlinkable_block_exception.
   **Plan Task 1.10**

### hello_message Field Order

9. **Upstream field order restored.** No PQ fields in reflected struct.
   PQ data in user_data map only. Evidence: core_messages.cpp lines 75-84
   match upstream exactly.
   **Plan Task 1.6**

10. **signed_shared_secret is fc::ecc::compact_signature.** Not a variant.
    Legacy peer reads it correctly.
    **Plan Task 1.6**

11. **user_data carries PQ handshake data.** Keys: pq_version,
    pq_memo_key, pq_kem_ephemeral, pq_transcript_sig, pq_format.
    **Plan Task 1.6, 3.2**

## Output

```json
{"skill":"pqc-p2p-transport-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PT-01","severity":"Critical|Important|Minor|Note","check":"bidir-kem|lexicographic-order|transcript-sig|downgrade|hello-order|format-fingerprint","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = single-direction KEM, shared secrets ordered by
arrival, silent downgrade, hello_message breaks legacy peers, transcript
unsigned. `Important` = format fingerprint mismatch not explicit,
pq_required not honored. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Only initiator encapsulates (responder does not).
- Shared secrets combined in peer-arrival order.
- hello_message has signed_signature variant in the middle.
- PQ fields in reflected hello_message struct instead of user_data.
- Downgrade to classical when pq_required=true.
- No transcript signature verification in v2.