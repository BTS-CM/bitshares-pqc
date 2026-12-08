# BTS-PQ-1 Security Target

**Status:** Draft  
**Date:** 2026-12-08  
**Version:** 1.0

This document states what the BTS-PQ-1 hard fork design **does not protect**.
These are non-guarantees—limits of the system design that users, exchanges,
and custodians must understand and plan around. Each limit is stated as a
deliberate design boundary, not an oversight.

---

## 1. Historical Memos Are Eventually Public

**Statement:** Memos encrypted under the legacy secp256k1 ECDH key agreement
before the PQ1 memo registry activation are vulnerable to harvest-now-decrypt-
later (SNDL). Once a quantum-capable adversary breaks secp256k1, all historical
memos encrypted with classical keys become public. The PQ1 memo registry closes
the window for *new* memos, but cannot retroactively protect historical ones.

**Why this is not protected:** Retroactively re-encrypting historical memos
would require every account holder to actively rotate their memo keys and
re-encrypt all historical memos—a migration that cannot be enforced
automatically and would require user action for every account.

**Mitigation:** Ship the no-fork PQ1 memo registry months before the hard fork
so new memos use PQ encryption immediately. Users should re-key their memo
keys before the hard fork activation.

---

## 2. A Stolen Active Key Can Spend Liquid Funds

**Statement:** If an account's active key is compromised, the attacker can
spend all liquid (non-vault, non-time-delayed) funds immediately. The PQ
hard fork does not prevent this; it only changes the cryptographic algorithm
used for signatures.

**Why this is not protected:** Key custody is a user responsibility. The
blockchain cannot distinguish between a legitimate owner and an attacker who
holds the active key.

**Mitigation:** Use the Protected Account Profile (BSIP-150) with owner-change
delays, guardian sets, and vault accounts for high-value holdings. Use
hardware wallets for key storage.

---

## 3. A Single Broken Hash Family Is Survivable Only With Family Separation

**Statement:** If one hash family (e.g., SHA-2) is cryptanalytically broken,
PQ commitments that rely solely on that family are compromised. The BTS-PQ-1
design uses dual hash families (SHA-2 and SHA-3) for PQ commitments, but only
where family separation has been explicitly applied.

**Why this is not protected:** Not all consensus paths use dual hash families.
Legacy paths (block ids, transaction ids, address checksums) still use
RIPEMD-160/SHA-256. If a weakness is found in one family, paths that depend
solely on that family are vulnerable.

**Mitigation:** New-era identifiers and commitments use dual hash families.
Legacy paths remain vulnerable to advances in hash cryptanalysis.

---

## 4. Governance Can Change Fees and Limits Within the Invariant Floor

**Statement:** The committee can change fee parameters, size limits, and
signature budgets through the normal governance process, subject to the
crypto-agility governance floors (BSIP-148). The committee cannot disable the
last PQ family or re-enable classical-only authorities after sunset, but can
adjust economic parameters within the invariant floor.

**Why this is not protected:** Crypto-agility requires the ability to adjust
parameters as technology and economics evolve. Binding all parameters forever
would prevent necessary adaptation.

**Mitigation:** Users should monitor committee proposals and parameter
changes. Exchanges and custodians should monitor fee changes that affect
their operations.

---

## 5. Pure-JS PQ Signing Is Not Constant-Time

**Statement:** Pure-JavaScript PQ signing (in bitshares-js) is not
constant-time and is limited to verification and low-value hot wallets. JS
cannot provide the same side-channel resistance as native code, and the
browser environment exposes additional timing attack vectors.

**Why this is not protected:** JavaScript engines do not guarantee
constant-time execution. JIT compilation, garbage collection, and browser
scheduling introduce timing variations that cannot be eliminated.

**Mitigation:** Use JS PQ signing only for verification and low-value hot
wallets. Use native code (core C++ or HSM) for high-value signing operations.

---

## 6. HSMs and Hardware Wallets Have a PQ Firmware Gap

**Statement:** Hardware Security Modules (HSMs) and hardware wallets may not
have firmware support for PQ algorithms (ML-DSA-87, ML-KEM-1024) at the time
of the hard fork. Users relying on HSMs for PQ key storage may need to wait
for firmware updates.

**Why this is not protected:** Hardware wallet firmware development and
certification cycles are outside the control of the BitShares project.
PQ algorithm support depends on individual vendors.

**Mitigation:** Users with HSMs should contact their vendors about PQ
firmware support. Use software-based PQ key storage as an interim measure.

---

## 7. A Hybrid Signature Is Only as Independent as Its Key Derivation

**Statement:** A hybrid signature (classical + PQ) is only as strong as the
independence of its two legs. If both legs are derived from the same seed
or entropy source, a compromise of that source compromises both legs.

**Why this is not protected:** Key derivation is a user responsibility. The
blockchain cannot verify that classical and PQ keys were derived from
independent entropy sources.

**Mitigation:** Use the independent-entropy option (OS entropy mixed with
password-derived seed via HKDF-SHA-384) for brainkey derivation. Use
independent randomness sources for classical and PQ key generation.

---

## Conclusion

The BTS-PQ-1 hard fork provides strong post-quantum protection for new
transactions and authorities, but it does not protect against all threats.
Users, exchanges, and custodians must understand these limitations and take
appropriate mitigations for their specific use cases.

This security target will be updated as the program evolves. Retractions of
prior claims are documented in `docs/retractions.md`.
