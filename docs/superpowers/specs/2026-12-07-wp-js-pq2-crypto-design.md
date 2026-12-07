# WP-J2 (js/pq2-crypto) design — bitshares-js PQ memo/signing

## Intent and why
Close the harvest-now-decrypt-later memo window before the hard fork by adding
post-quantum memo signing/encryption to bitshares-js, byte-identical to the
Python BSIP-139 implementation so all clients interop. JS mirrors core's
variant types (already done in WP-J1) and adds ML-KEM-1024 encapsulation +
AES-256-GCM memo encryption, PQ1 interim format, and HKDF-SHA-384 PQ brainkey
derivation. @noble/post-quantum is verification-tier only (low-value hot
wallets); high-value signing routes to WASM/native per Section 7.3 policy.

## Goals / non-goals / anti-goals
- Goals: JS↔Python PQ memo round-trip; ML-KEM-1024 encaps/decaps; ML-DSA-87
  verify; AES-256-GCM; PQ1 magic prefix; HKDF-SHA-384 brainkey derivation;
  signing-path policy; AX-J2 KATs + round-trip tests.
- Non-goals: ML-DSA signing (key generation/signing is native/WASM territory,
  out of JS verification tier); full wallet v2 (WP-J3); ws-tls (WP-J4).
- Anti-goals: @noble/post-quantum for high-value browser signing without
  WASM/native; diverging from Python's canonical wire format.

## Constraints
- Python wire format (BSIP-139) is frozen: `[0x01][sender EK 1568][ct 1568][nonce 12][ct||tag]`;
  shared secret -> HKDF-SHA-384(salt="", info=SHA-384("BTS-PQ-memo-v1"+"-pq"/"-hybrid"+sender_ek+recipient_ek+ct), L=32) -> AES-256-GCM key;
  plaintext = SHA-256(message)[:4] + message.
- @noble/post-quantum for verification tier only; policy blocks high-value use
  unless overridden.
- One commit per checklist item, conventional-commit messages, AX-J2 tests
  land with the code.

## Approach (one sensible way)
1. Add `@noble/post-quantum` dependency; wrap ML-DSA-87 verify +
   ML-KEM-1024 encaps/decaps in `lib/ecc/src/pq.js` with a `PQ_POLICY_TIER`
   switch (verification | high-value) that blocks noble on high-value unless
   overridden; WASM/native delegation stub for high-value.
2. `lib/ecc/src/pq_memo.js`: encode/decode matching Python's canonical layout
   + PQ1 magic prefix `"PQ1"` inside `memo.message`; hybrid flag selects the
   `-hybrid` context string (matches Python exactly, context-string-only).
3. `lib/ecc/src/brainkey_pq.js`: `HKDF-SHA-384(brainkey, "BTS-PQ-v1" ||
   account_index || role)` -> ML-DSA-87 key seed, per BSIP-138.
4. AES-256-GCM via Node `crypto` (with Web Crypto shim note for browsers).
5. Tests: KATs, JS↔Python round-trip using golden fixtures, policy test.

Approach chosen because Python's format is already frozen and interop (AX-J2,
WP-X3) is the binding constraint; deviating would break cross-client
compatibility.

## Parts left to the builder
- Exact test vector values (KATs) — derive from @noble/post-quantum output at
  implement time, then freeze as golden fixtures.
- Web Crypto shim detail for browser AES-GCM — note only, Node path is primary.
