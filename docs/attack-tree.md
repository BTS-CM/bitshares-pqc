# BTS-PQ-1 Priced Attack Tree

This document cross-references the seven non-guarantees declared in
`docs/deliverable/security-target.md` (BTS-PQ-1 Base Specification §4.15).
Each attack vector lists the non-guarantee it targets, the prerequisite
conditions, the estimated cost to execute, and the mitigation in place.

Cost estimates are order-of-magnitude in USD and reflect the attacker's
resource requirement (hardware, time, expertise) at the time of writing
(2026). They are not security guarantees.

---

## Non-Guarantee 1: Post-Quantum Confidentiality Before Fork Activation

**Source:** security-target.md §1  
**Property not promised:** PQ1 registry memos encrypted before fork activation
are not consensus-protected; a harvest-now-decrypt-later adversary who records
PQ1 registry entries can decrypt them after the fork if they break ML-KEM-1024.

### Attack 1.1: Harvest PQ1 registry entries, break ML-KEM-1024 post-fork

- **Prerequisites:** Record all PQ1 `custom_operation` registry entries before
  HARDFORK_BTS_PQ_1_TIME. Access to a cryptanalytically relevant quantum
  computer capable of attacking ML-KEM-1024.
- **Estimated cost:** $10,000,000+ (fault-tolerant quantum computer capable of
  ML-KEM-1024 key recovery) plus recording infrastructure.
- **Mitigation:** PQ1 registry is consensus-neutral and best-effort. Users
  requiring forward secrecy must wait for fork activation and on-chain PQ memo
  enforcement, or use out-of-band key exchange. PQ1 entries are retired at
  sunset T.

---

## Non-Guarantee 2: SLH-DSA Stateful Security for Account Keys

**Source:** security-target.md §2  
**Property not promised:** SLH-DSA is reserved for the agility registry and
release signing only; never used for account authority keys, witness signing,
or memo encryption.

### Attack 2.1: SLH-DSA state exhaustion or reuse

- **Prerequisites:** Convince the committee to activate SLH-DSA (tag 2) for
  account authority keys via `disabled_pq_schemes` changes. Exploit stateful
  key reuse (if SLH-DSA were stateful) to forge signatures.
- **Estimated cost:** Moderate governance attack cost plus implementation
  effort to activate SLH-DSA for account keys (currently not supported).
- **Mitigation:** SLH-DSA is stateless via OpenSSL (FIPS 205). It remains in
  the agility registry slot only. The `pq_public_key_type` variant rejects
  tag 2 for authority keys in Fork 1.

---

## Non-Guarantee 3: Constant-Time Execution of OpenSSL Backend

**Source:** security-target.md §3  
**Property not promised:** The `fc` PQ wrappers delegate all crypto to
OpenSSL 3.5's EVP provider. No independent constant-time verification of the
OpenSSL ML-DSA-87, ML-KEM-1024, or SLH-DSA implementations is performed.

### Attack 3.1: Side-channel key extraction via OpenSSL PQ operations

- **Prerequisites:** Local or co-resident execution on the same physical
  hardware as a node performing ML-DSA-87 signing or ML-KEM-1024
  encapsulation. Ability to measure cache or timing behavior.
- **Estimated cost:** $50,000–$500,000 (hardware, measurement setup, expertise
  in side-channel analysis against OpenSSL EVP PQ provider).
- **Mitigation:** Constant-time execution is the responsibility of the OpenSSL
  project and its FIPS 140-3 validation. The `fc` layer adds no
  variable-time logic. dudect timing tests are run nightly
  (`.github/workflows/nightly-pq.yml`) for ML-DSA-87 signing, ML-KEM-1024
  encapsulation, and hybrid combiner.

---

## Non-Guarantee 4: Classical Signature Validity After Sunset T

**Source:** security-target.md §4  
**Property not promised:** After legacy sunset time T, secp256k1 signatures
are rejected by consensus. No classical signature on any transaction type will
be accepted.

### Attack 4.1: Replay a legacy-signed transaction after sunset

- **Prerequisites:** Obtain a valid legacy-signed transaction from before
  sunset T. Submit it to the chain after sunset T.
- **Estimated cost:** Negligible (transaction capture and rebroadcast).
- **Mitigation:** `tx_legacy_sig_rejected` exception thrown in `db_block.cpp`
  for any transaction where `has_only_legacy_signatures()` returns true after
  HARDFORK_BTS_PQ_1_TIME when the sunset latch is engaged. Legacy-only
  transactions are rejected immediately once `pq_emergency_sunset` is set.

### Attack 4.2: Committee re-enables ECDSA-only authorities after sunset

- **Prerequisites:** Unanimous or supermajority committee vote proposing a
  `pq_authority_deadline` change that clears or extends the deadline after
  sunset T.
- **Estimated cost:** High (coordination of 80%+ of witnesses/committee
  members).
- **Mitigation:** `committee_member_evaluator.cpp` rejects any proposed
  `pq_authority_deadline` change that clears it or extends it after sunset.
  ECDSA-only authorities cannot be re-enabled after sunset.

---

## Non-Guarantee 5: Confidential Operation Recovery After Fork 3

**Source:** security-target.md §5  
**Property not promised:** Blind transfers, confidential assets, and Pedersen
commitments (secp256k1-zkp) are permanently disabled for new operations after
fork activation. The governed exit window only permits unblinding of existing
commitments.

### Attack 5.1: Create a new confidential operation after fork

- **Prerequisites:** Submit a `blind_transfer` or `confidential_asset`
  operation after HARDFORK_BTS_PQ_1_TIME.
- **Estimated cost:** Negligible (transaction submission).
- **Mitigation:** Fork-gated evaluation rejects all new confidential
  operations immediately at fork activation. secp256k1-zkp is frozen for
  historical replay only.

### Attack 5.2: Recover blinded funds after exit window closes

- **Prerequisites:** Hold blinded funds whose unblinding exit window has
  expired. Attempt to unblind after the governed 12-month+ window.
- **Estimated cost:** Negligible (submission attempt), but funds remain locked.
- **Mitigation:** No recovery path exists post-exit window by design. Funds
  in blinded commitments are permanently inaccessible after the exit window.

---

## Non-Guarantee 6: Cross-Chain Replay Protection Between Legacy and PQ Chains

**Source:** security-target.md §6  
**Property not promised:** A transaction valid on the legacy chain (pre-fork)
may be replayed on the PQ chain after activation if it uses only legacy
signatures and the sunset latch is not yet engaged.

### Attack 6.1: Replay a legacy transaction on the PQ chain

- **Prerequisites:** Capture a valid legacy-signed transaction pre-fork.
  Submit it on the PQ chain before the sunset latch engages.
- **Estimated cost:** Negligible (capture and rebroadcast).
- **Mitigation:** Fork-gated sunset rejects legacy-only signatures after T.
  Chain ID change at fork. Canonical state hash anchoring starts new-node
  sync from PQ checkpoint. Exchanges and custodians must reject legacy-format
  deposits after fork activation.

---

## Non-Guarantee 7: Quantum Resistance of secp256k1 ECDH in P2P Handshake (Legacy Mode)

**Source:** security-target.md §7  
**Property not promised:** When `pq_required = false` (default), the
bidirectional P2P handshake falls back to secp256k1 ECDH + HKDF-SHA-384.
This legacy path is not quantum-resistant.

### Attack 7.1: Passive P2P session key recovery via quantum attack on ECDH

- **Prerequisites:** Passive network position to observe P2P handshakes
  between peers with `pq_required = false`. Cryptanalytically relevant quantum
  computer to break secp256k1 ECDH.
- **Estimated cost:** $10,000,000+ (quantum computer capable of secp256k1
  ECDH key recovery) plus passive network access.
- **Mitigation:** Operators requiring quantum-resistant P2P must set
  `pq_required = true` in `config.ini`. Legacy peers are refused with
  `pq_required_but_peer_is_legacy`. The bidirectional ML-KEM-1024 KEM
  handshake with transcript signing provides downgrade protection when
  enabled.

---

## Cost Summary

| Attack ID | Targets Non-Guarantee | Estimated Cost | Feasibility (2026) |
|-----------|----------------------|----------------|---------------------|
| 1.1 | NG-1 (PQ1 memo confidentiality) | $10,000,000+ | Not feasible (no CRQC) |
| 2.1 | NG-2 (SLH-DSA state) | Moderate | Not feasible (SLH-DSA not activated for account keys) |
| 3.1 | NG-3 (OpenSSL constant-time) | $50,000–$500,000 | Feasible with local/co-resident access |
| 4.1 | NG-4 (legacy replay after sunset) | Negligible | Feasible until sunset latch engages |
| 4.2 | NG-4 (ECDSA re-enable) | High | Mitigated by governance invariants |
| 5.1 | NG-5 (new confidential op) | Negligible | Mitigated by fork-gated rejection |
| 5.2 | NG-5 (post-window recovery) | Negligible | By design — funds permanently locked |
| 6.1 | NG-6 (cross-chain replay) | Negligible | Mitigated by sunset + chain ID change |
| 7.1 | NG-7 (P2P ECDH quantum) | $10,000,000+ | Not feasible (no CRQC); mitigated by pq_required=true |

---

## Relationship to Security Target

Each attack above maps one-to-one to a non-guarantee in
`docs/deliverable/security-target.md`. Implementers and auditors must not
assume any of the listed properties hold. Where a mitigation exists, it is
noted; where none exists (e.g., NG-5 post-window recovery), the limitation is
intentional by design.
