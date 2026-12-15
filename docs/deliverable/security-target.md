# BTS-PQ-1 Security Target

This document enumerates the seven non-guarantees declared in BTS-PQ-1 Base Specification §4.15.
Each item states a property the protocol does **not** promise. Implementers and auditors must not
assume these properties hold.

---

## 1. Post-Quantum Confidentiality Before Fork Activation

**Non-guarantee:** Memos encrypted with ML-KEM-1024 + AES-256-GCM before HARDFORK_BTS_PQ_1_TIME
are not consensus-protected. A harvest-now-decrypt-later adversary who records the PQ1 registry
entries can decrypt them after the fork if they break ML-KEM-1024.

**Rationale:** The PQ1 registry uses `custom_operation` (consensus-neutral). No fork-gated rule
rejects or rewrites pre-fork PQ memos. The registry is a best-effort mitigation deployed months
before the hard fork.

**Mitigation:** Users who require forward secrecy must wait for fork activation and on-chain
PQ memo enforcement, or use out-of-band key exchange.

---

## 2. SLH-DSA Stateful Security for Account Keys

**Non-guarantee:** SLH-DSA (FIPS 205) is reserved for the agility registry and release signing only.
It is **never** used for account authority keys, witness signing, or memo encryption.

**Rationale:** SLH-DSA state management (or stateless parameter selection) introduces operational
complexity incompatible with the account-authority model. The protocol limits SLH-DSA to
registry-only slots where state can be managed centrally (release signing) or not at all (agility).

**Note:** SLH-DSA-SHA2-128s/256s are implemented statelessly via OpenSSL. The "stateful" warning
in earlier drafts applied to LMS/XMSS, not SLH-DSA.

---

## 3. Constant-Time Execution of OpenSSL Backend

**Non-guarantee:** The `fc` PQ wrappers delegate all crypto to OpenSSL 3.5's EVP provider.
No independent constant-time verification of the OpenSSL ML-DSA-87, ML-KEM-1024, or SLH-DSA
implementations is performed in this codebase.

**Rationale:** Side-channel resistance of the underlying provider is the responsibility of the
OpenSSL project and its FIPS 140-3 validation. The `fc` layer adds no variable-time logic.

**Scope:** This non-guarantee covers only the OpenSSL backend. If AWS-LC or liboqs backends are
enabled, their constant-time properties must be evaluated separately.

---

## 4. Classical Signature Validity After Sunset T

**Non-guarantee:** After legacy sunset time T (Gate G2 + governed window), secp256k1 signatures
are **rejected** by consensus. No classical signature on any transaction type will be accepted.

**Rationale:** The sunset is a one-way gate. The `tx_legacy_sig_rejected` exception is thrown in
`db_block.cpp` for any transaction where `has_only_legacy_signatures()` returns true after
HARDFORK_BTS_PQ_1_TIME when the sunset latch is engaged.

**Note:** This is an intentional design, not a gap. The non-guarantee clarifies that no fallback
or dual-signature mode exists post-sunset.

---

## 5. Confidential Operation Recovery After Fork 3

**Non-guarantee:** Blind transfers, confidential assets, and Pedersen commitments (secp256k1-zkp)
are **permanently disabled** for new operations after HARDFORK_BTS_PQ_1_TIME. The governed exit
window only permits unblinding of **existing** commitments. No new confidential operations can be
created.

**Rationale:** secp256k1-zkp is quantum-vulnerable and has no PQ replacement in CNSA 2.0. The
protocol freezes it for historical replay only.

**Note:** The 12-month+ exit window is a governance parameter, not a consensus rule. The hard fork
disables new confidential operations immediately.

---

## 6. Cross-Chain Replay Protection Between Legacy and PQ Chains

**Non-guarantee:** A transaction valid on the legacy chain (pre-fork) may be replayed on the PQ
chain after activation if it uses only legacy signatures and the sunset latch is not yet engaged.
The protocol relies on the sunset latch and `disabled_pq_schemes` to prevent indefinite replay.

**Rationale:** The hybrid transition period allows both signature types. Replay is prevented by:
- Fork-gated sunset (legacy-only signatures rejected after T)
- Chain ID change at fork: **NOT IMPLEMENTED** - chain ID remains unchanged at activation
- Canonical state hash anchoring: **DEFERRED** to Fork 2 per A3 §4.15 / BSIP-145

**Residual risk:** During the window between hard fork activation and sunset, a legacy-signed
transaction can be replayed on the PQ chain. Exchanges and custodians must reject legacy-format
deposits after fork activation and require PQ-signature-containing transactions only.

**Note:** Chain ID change at fork (BTS-PQ-1 Base Spec §4.15) was evaluated and deferred.
Canonical state hash anchoring is deferred to Fork 2 per spec readiness model.

---

## 7. Quantum Resistance of secp256k1 ECDH in P2P Handshake (Legacy Mode)

**Non-guarantee:** When `pq_required = false` (default), the bidirectional P2P handshake falls back
to secp256k1 ECDH + HKDF-SHA-384. This legacy path is **not** quantum-resistant.

**Rationale:** The `pq_required` config flag allows operators to enforce PQ-only peers. The default
permits legacy peers for network compatibility during transition.

**Mitigation:** Operators who require quantum-resistant P2P must set `pq_required = true` in
`config.ini`. Legacy peers will be refused with `pq_required_but_peer_is_legacy`.

---

## Retraction Log

See `docs/retractions.md` for the complete retraction log covering all deviations from prior
specifications (A1 pi314x adoption, A2 PR #2869 adoption) and the adjudications recorded in the
A3 Repair Specification.

Run `python3 tooling/check_retractions.py` to verify the retraction log against the current spec.