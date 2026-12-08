---
name: pqc-memo-registry-audit
description: >
  Use when auditing the PQ1 memo format and registry (WP-C8, Plan Task 3.1):
  fail-closed PQ memo envelope, sender-read asymmetry, activation-aware path
  selection, bidirectional P2P combiner, and the HKDF-SHA-384 decision
  record. Triggers: reviewing protocol/pq_memo.hpp, wallet/wallet.cpp,
  protocol/memo.hpp, and the PQ1 interim registry implementation.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Memo Registry Audit (BTS-PQ-1-A3 Aligned)

## Overview

The PQ1 memo format closes the SNDL (store-now-decrypt-later) window before
the hard fork. It uses a fail-closed envelope: ML-KEM-1024 encapsulation
to the recipient's PQ memo key, AES-256-GCM encryption, and a local copy
path so the sender can read their own sent memos. No classical fallback.
The PQ1 registry is a no-fork, append-only store for memo keys.

This skill aligns with **Spec Sections 4.6, 5.2, 5.3, 7.1** and **Plan Tasks 3.1, 3.2**.
It covers acceptance gates **AX-R10, AX-R11**.

## When to Use

- Reviewing PQ memo envelope structure (version, key IDs, KEM ciphertext,
  nonce, AEAD ciphertext)
- Auditing fail-closed encryption: error on failure, never classical fallback
- Checking sender-read asymmetry: sender can read own memos via local copy
- Verifying activation-aware path selection: classical before latch, PQ after
- Auditing P2P bidirectional KEM combiner (HKDF-SHA-384 with ordered secrets)
- Checking PQ1 registry: append-only, indexed by account, key ID = SHA-256(tag||key)

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), protocol
variant types (pqc-protocol-variant-audit), wallet v2 KDF (pqc-wallet-v2-audit).

## Rules (no exceptions)

1. **Fail-closed encryption.** Encryption failure produces an error,
   never a classical memo. No try/catch that falls back.

2. **Sender-read asymmetry.** The sender encrypts a local copy with their
   own PQ memo key. wallet_api::get_pq_memo_key() and import_pq_memo_key()
   report an own key as own.

3. **Activation-aware path.** Hybrid path (classical + PQ) only selected
   when `database::is_pq_serialization_active()` is true. Before latch,
   only classical path is used.

4. **Bidirectional P2P KEM.** Both peers contribute ML-KEM-1024 encapsulation
   to each other's PQ memo key. Shared secrets ordered by public key bytes
   (lexicographic), combined via HKDF-SHA-384 with transcript hash as salt.

5. **Downgrade refusal.** `pq_required` config: when true and peer cannot
   do v2, connection closed with pq_required_but_peer_is_legacy.

6. **Registry is append-only.** No key deletion, no key replacement without
   explicit account_migrate_pq. Key ID = SHA-256(tag || raw_key).

7. **Memo envelope format.** Version byte (0x01), recipient_key_id (32 B),
   sender_key_id (32 B), ML-KEM ciphertext (1568 B), nonce (12 B),
   AEAD ciphertext (variable). Domain separation: "BTS-PQ-MEMO/v1".

## Checklist (every item, in order)

### PQ Memo Envelope

1. **Envelope structure.** version=1, recipient_key_id, sender_key_id,
   kem_ct (1568 B), nonce (12 B), aead_ct. Evidence: pq_memo.hpp struct.
   **Plan Task 3.1**

2. **Fail-closed encryption.** `memo_data::set_pq_message` throws on any
   encryption error; no classical fallback. Test:
   `encryption_failure_never_falls_back_to_classical` passes.
   **Plan Task 3.1**

3. **Sender local copy.** Sender encrypts second envelope with own PQ memo
   key; wallet_api::get_pq_memo_key() reports own key as own. Test:
   `sender_can_read_its_own_sent_memo` passes.
   **Plan Task 3.1**

4. **Legacy recipient derives identical AES key.** Classical path uses
   ECDH + SHA-512 exactly as before; test `legacy_recipient_derives_a_byte_identical_aes_key` passes.
   **Plan Task 3.1**

5. **Hybrid path not selected before activation.** Check
   `database::is_pq_serialization_active()` before selecting PQ path.
   Test: `hybrid_path_is_not_selected_before_activation` passes.
   **Plan Task 3.1**

### Registry

6. **PQ1 registry append-only.** Custom operation writes registry entry;
   no delete/replace without account_migrate_pq. Indexed by account ID.
   **Plan Task 3.1**

7. **Key ID = SHA-256(tag || key).** Consistent across C++, JS, Python.
   Test: `foreign_implementation_recovers_plaintext_from_the_vector` passes.
   **Plan Task 3.1, 1.7**

### P2P Transport

8. **Handshake version v2.** Initiator sends ML-KEM ciphertext to
   responder's PQ memo key from user_data["pq_memo_key"]; responder
   replies with own ciphertext. Both derive
   HKDF-SHA-384(ikm = ecdh_secret || ss_i2r || ss_r2i, salt = transcript_hash, info = "BTS-PQ-P2P/v1").
   **Plan Task 3.2**

9. **Lexicographic secret ordering.** Shared secrets ordered by public key
   bytes so both sides compute identical transcript. Test:
   `direction_order_does_not_matter` passes.
   **Plan Task 3.2**

10. **Legacy peer stays connected when pq_required=false.** Test:
    `legacy_peer_stays_connected_when_pq_not_required` passes.
    **Plan Task 3.2**

11. **Legacy peer refused when pq_required=true.** Test:
    `legacy_peer_is_refused_when_pq_required` passes.
    **Plan Task 3.2**

12. **hello_message field order restored.** Upstream order: user_agent,
    core_protocol_version, inbound_address, inbound_port, outbound_port,
    node_public_key, signed_shared_secret (fc::ecc::compact_signature),
    chain_id, user_data. PQ data in user_data only.
    **Plan Task 1.6, 3.2**

## Output

```json
{"skill":"pqc-memo-registry-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PM-01","severity":"Critical|Important|Minor|Note","check":"envelope|fail-closed|sender-read|activation|p2p-bidir|downgrade|registry|hello-order","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = fail-closed violated, classical fallback exists,
sender cannot read own memo, hybrid path active before latch, single-
direction KEM, hello_message breaks legacy peers. `Important` = registry
not append-only, key ID mismatch across languages, downgrade not refused
when pq_required=true. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Encryption catches exception and continues with classical path.
- Sender local copy missing or uses different key derivation.
- PQ memo path selected before pq_serialization_active latch.
- Only one ML-KEM encapsulation in handshake.
- Shared secrets mixed in arrival order instead of lexicographic.
- hello_message has PQ fields in the middle of reflected struct.
- Registry allows key replacement without migration op.