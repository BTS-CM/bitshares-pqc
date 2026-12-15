# AR8b — Deepening pass, previously-uncovered areas
Repo: /home/z/my-project/repos/bitshares-core @ f21f0a12 (post-quantum-bitshares), base 28b4bd51. Read-only audit; no files modified.
Prior-round items are NOT re-reported. Conflicting-2030/2031 constants re-verified as still present (see F10 note).

Severity scale: CRITICAL / HIGH / MEDIUM / LOW / INFO.
"Spec" = BTS-PQ-1-A3 as quoted in the task brief.

---

## NUMBERED FINDINGS

### F1 — HIGH — Sunset guard does not actually require a *verified* PQ signature; any pq_signatures entry suppresses it, and skip flags bypass it
FILE: libraries/chain/db_block.cpp:1003-1022, 943-971; libraries/protocol/transaction.cpp:435-441
WHAT (quote):
```cpp
// db_block.cpp:1016-1021
   if( sunset_reached )
   {
      if( trx.has_only_legacy_signatures() )
         FC_THROW_EXCEPTION( tx_legacy_sig_rejected, ... );
```
```cpp
// transaction.cpp:435-441
bool signed_transaction::has_only_legacy_signatures() const
{
   // ...
   return pq_signatures.value.empty();
}
```
WHY: The comment claims "This check runs regardless of skip flags to ensure consensus enforcement" (db_block.cpp:1006-1007), and that part is true (it sits outside the `if( 0 == (skip & skip_transaction_signatures) )` block, which ends at line 1001). But the guard only checks that the gated list `trx.pq_signatures.value` is non-empty. In current format an attacker can append a 1-byte garbage "PQ signature" envelope; nothing here verifies it. Actual signature verification happens in `trx.verify_authority(...)` at db_block.cpp:968-971 — which IS skipped when `skip_transaction_signatures` is set (e.g. block replay with `--replay-blockchain` skip sets, and self-generated blocks at db_block.cpp:591/733 always push with `skip | skip_transaction_signatures`). So under skip flags a block full of bogus "PQ" transactions passes consensus enforcement, and post-sunset blocks containing zero valid PQ signatures can be accepted during replay. More importantly, `check_authority` (transaction.cpp:222-224) gates PQ verification on `_tx_digest.data()[0] != 0` — a digest whose first byte is zero skips PQ verify entirely even without skip flags (already recorded; the interaction means the sunset guard's "at least one PQ signature" guarantee is only as strong as the weakest of these layers).
Also note db_block.cpp:976-1000: the PQ signature-data FEE check is inside the skip-signatures block, so replay never re-bills it — consistent with classical fees, acceptable, but it means the byte-budget (`max_bytes` on the store, line 956) is likewise skipped on replay.
HOW TO FIX: In the sunset guard, require at least one *cryptographically verified* PQ signature: have `verify_authority` return/record verified PQ key refs and assert on them post-sunset, rather than checking list non-emptiness. Document explicitly which skip flags are consensus-safe post-sunset.
CONFIDENCE: HIGH (code-quoted; skip-flag bypass is structural).

### F2 — HIGH — Classical-transfer sunset hard-codes "activation + 182 days" with a second, duplicated activation constant, diverging from the parameterized deadline
FILE: libraries/chain/transfer_evaluator.cpp:86-101; libraries/protocol/chain_parameters.cpp:9-14; libraries/chain/db_maint.cpp:235-237
WHAT (quote):
```cpp
// transfer_evaluator.cpp:89
      if( d.head_block_time() >= HARDFORK_BTS_PQ_1_TIME + fc::seconds( 182 * 86400 ) )
```
```cpp
// chain_parameters.cpp:9-14
   // PQ activation = HARDFORK_BTS_PQ_1_TIME (Jan 1 2030, 1893456000).
   static constexpr uint32_t PQ_HARDFORK_BTS_PQ_1_TIME_SEC = 1893456000u;
   static constexpr uint32_t PQ_AUTHORITY_DEADLINE_MIN_SEC = PQ_HARDFORK_BTS_PQ_1_TIME_SEC + 2u * 365u * 86400u;
   static constexpr uint32_t PQ_WITNESS_DEADLINE_MIN_SEC   = PQ_HARDFORK_BTS_PQ_1_TIME_SEC + 182u * 86400u;
```
WHY: The spec §4.11 migration ladder and §sunset tie the classical-recipient refusal to the **committee-configured `pq_authority_deadline`** (floored at activation+2y). Instead, transfer_evaluator refuses any classical-only **recipient** at activation+182 days — that is the *witness* deadline ladder point, not the authority deadline, and it ignores the committee's `pq_authority_deadline` entirely. Two independent effects: (a) the refusal starts ~18 months earlier than the spec's earliest legal authority deadline (activation+182d < activation+2y floor), locking classical-only accounts out of receiving funds long before the earliest date the committee may lawfully set; (b) the mechanism uses `HARDFORK_BTS_PQ_1_TIME` (2031 constant per CORE_PQ_1.hf) while chain_parameters.cpp independently hard-codes 1893456000 (2030) for its floors — so if the .hf constant is ever corrected in one place, the ladder breaks. Also only the *recipient* is refused; a classical-only *sender* is merely wlog'd (transfer_evaluator.cpp:67-84), so funds already on classical accounts can still move but can never come back once spent to a classical recipient — arguably strand-inducing and asymmetric vs. spec ("after the deadline a transfer to a classical-only account is refused" — the recipient side IS implemented, so the bare §sunset behavior is PRESENT, but the deadline source is wrong).
HOW TO FIX: Gate on `chain_params.get_pq_authority_deadline()` (with its validated floor), not on `HARDFORK_BTS_PQ_1_TIME + 182 days`. Single-source the activation literal via the .hf constant.
CONFIDENCE: HIGH.

### F3 — HIGH — `get_pq_migration_stats` (Gate G2 metric) counts authority *weights*, not account value, and includes a dead loop
FILE: libraries/app/database_api.cpp:2771-2790; libraries/chain/pq_authority_classification.cpp:22-104
WHAT (quote):
```cpp
// database_api.cpp:2781-2787
   const auto& witness_idx = _db.get_index_type<witness_index>().indices().get<by_id>();
   for( const auto& wit : witness_idx )
   {
      // Witness authority is just the signing key, not a full authority object
   }
```
```cpp
// pq_authority_classification.cpp:66-69 (classify_authority)
   for( const auto& ka : auth.key_auths )
   {
      result.classical_weight += ka.second;
      result.has_classical_keys = true;
   }
```
WHY: Spec §4.12 Gate G2 requires "percent of active-account **value** on PQ authorities". The implementation sums the *weights* in the authority maps (uint64 sums of weight entries, whose per-entry max is 65535 by `weight_type`), not balances/value; `pq_migration_stats::gate_g2_migrated_value()` therefore reports a weight sum mislabeled as "value". A committee relying on it for Gate G2 would promote on meaningless numbers (an account with 1/1 threshold and two 1-weight PQ keys counts "2"). The witness loop body is empty — witnesses never contribute (comment admits it) — and `account_migrate_pq` refusals etc. never feed in. Also `classify_authority` still ignores `address_auths` (prior-round "unwired" claim confirmed at classification level too: classical_weight only sums key_auths, pq_key_auths; addresses counted in `total_weight` nowhere).
HOW TO FIX: Define Gate G2 value as e.g. sum of CORE balances (or vesting+cashback) of accounts whose classification is pq_only/and_hybrid, computed in maintenance (db_maint) and stored, then served by the API; drop or implement the witness loop.
CONFIDENCE: HIGH that this does not measure account value; MEDIUM on what the spec precisely meant by "value" (text not available in repo).

### F4 — HIGH — Hybrid tag-3 verification verifies only the ML-DSA leg; the classical leg and the BTS-PQ-HYBRID/v1 binding are never checked (extends the prior "digest not bound" finding to the store API)
FILE: libraries/protocol/transaction.cpp:246-261; libraries/protocol/src/pq_authorization.cpp:107-127
WHAT (quote):
```cpp
// transaction.cpp:246-261, case 3 inside check_authority
                  case 3: // Hybrid: [65-byte compact sig][4627-byte ML-DSA sig]
                  {
                     if( sig.size() != fc::HYBRID_SIGNATURE_SIZE ) break;
                     fc::hybrid_signature hyb( sig );
                     fc::mldsa87_public_key pk( k.first.data() );
                     fc::verify_result result = fc::pq_dual_verify(
                        pk,
                        std::vector<char>( _tx_digest.data(), _tx_digest.data() + 32 ),
                        hyb.mldsa87_signature() );
                     if( result.verified() )
                     {
                        verified_pq_weight += k.second;
                     }
                     break;
                  }
```
WHY: `pq_signature_store::hybrid_leg_digest` (pq_authorization.cpp:107-127) exists and computes SHA-384("BTS-PQ-HYBRID/v1"||chain_id||tx_digest||classical_sig||key_id) exactly as the spec's two-leg binding demands — but grep shows **no caller**: the only reference to `hybrid_leg_digest` is its own definition. check_authority's case 3 verifies only `hyb.mldsa87_signature()` against the plain SHA-256 tx digest and grants weight if the PQ leg alone verifies; `hyb.classical_signature()` is never recovered, never checked against the account's classical key_auths, and the hybrid domain never enters. So a "hybrid" signature whose classical leg is absent/garbage is accepted as hybrid weight. Prior round recorded the digest-not-bound issue at transaction.cpp:220-274; this is the concrete, previously-unrecorded confirmation that the *prepared* hybrid binding function is dead code and the classical leg is structurally unverified.
HOW TO FIX: In case 3, require `hyb.classical_signature()` to recover to a key present in `auth.key_auths` AND verify the ML-DSA leg over `hybrid_leg_digest(...)`; reject otherwise.
CONFIDENCE: HIGH (grep-verified no caller).

### F5 — HIGH — Committee can set `maximum_signature_data_size=0`-style parameters and absurd `pq_signature_data_fee` — no upper/lower bound validation on any new PQ parameter
FILE: libraries/protocol/chain_parameters.cpp:86-148 (validate()); chain_parameters.hpp:88-99
WHAT (quote): the entire `validate()` PQ section:
```cpp
      if( extensions.value.disabled_pq_schemes.valid() ) { ... 0x0F check ... }
      if( extensions.value.pq_authority_deadline.valid() ) { ...floor... }
      if( extensions.value.pq_witness_deadline.valid() ) { ...floor... }
```
That is all. There is NO validation for: `pq_signature_data_fee`, `maximum_signature_data_size`, `pq_exit_window_seconds`, `pq_migration_percent`, `chainbase_schema_version`.
WHY: Spec governance floors demand protected parameters. Concrete DoS/brick vectors, all reachable by a committee proposal (which per BTS governance is a small quorum):
- `pq_signature_data_fee = 0xFFFFFFFF` (uint32 per byte, ~4.29e9 CORE/byte; the fee is computed as `share_type(pq_fee_per_byte) * share_type(billable_bytes)` at db_block.cpp:994): with a 4627-byte sig minus 65, required fee ≈ 4627*4.29e9 ≈ 1.98e13 — exceeds GRAPHENE_MAX_SHARE_SUPPLY for any real account, bricking every PQ transaction on-chain (which post-sunset is *all* transactions, since classical-only is refused) until reversed; note the fee check is one-way: setting it back down requires another committee proposal + review period, during which the chain is unusable for PQ and classical alike. Effectively a governance kill switch with no floor.
- `pq_signature_data_fee = 0`: unbounded free PQ signature spam subject only to the store's `max_bytes` budget (which defaults to the same parameter — 0 means *no budget*, see pq_authorization.cpp:97 `if( _max_bytes != 0 && ... )`).
- `maximum_signature_data_size = 0`: db_block.cpp:954-957 constructs the store with `max_bytes=0` → budget check disabled (inverted sentinel: 0 means unlimited, not zero). So the "per-block signature-byte budget" the spec mandates can be silently turned off by committee.
- `pq_exit_window_seconds = 0`: closes the BSIP-141 blinded-balance exit window instantly (unblind_to_pq_account evaluate, confidential_evaluator.cpp:202-204 computes `HARDFORK_BTS_PQ_1_TIME + 0`), stranding blinded funds — violating the "disabling a scheme must not strand funds" invariant family.
- No overflow concern in the multiply itself (share_type is 64-bit and product of two 32-bit-ish values fits), so the classic 0xFFFFFFFF brick is economic, not arithmetic.
HOW TO FIX: Add bounds in `chain_parameters::validate()`: cap `pq_signature_data_fee` (e.g. ≤ some multiple of `price_per_kbyte` style fee units), require `maximum_signature_data_size >= minimum sane byte count (e.g. 8192) or explicitly encode "unlimited" rather than 0, floor `pq_exit_window_seconds >= 365*86400` per BSIP-141 "no less than 12 months".
CONFIDENCE: HIGH.

### F6 — HIGH — Two live serialization formats across the fork boundary: `signed_block_header` packs `state_anchor` unconditionally, but replay uses per-block format while *serving* uses a different rule — and `compute_state_hash` self-advertises as stub
FILE: libraries/chain/db_block.cpp:1242-1310 (compute_state_hash / compute_state_hash_for_block); libraries/protocol/block.cpp:90-112
WHAT (quote):
```cpp
// db_block.cpp:1300-1307 (compute_state_hash_for_block)
      // Note: For historical block state hash, we would need to reconstruct
      // the state as of that block. This is a simplified version that uses
      // current state for witnesses/committee/assets.
      // A full implementation would require state reconstruction from undo history.
```
WHY: `compute_state_hash` (the one bound into `state_anchor` and the PQ block signature per block.cpp:90-92 "state_anchor is intentionally NOT cleared") iterates live objects with `pq_format::current` forced (db_block.cpp:1264) — that part is real and deterministic. But `compute_state_hash_for_block` is a stub that hashes *current* header+params and admits it cannot reconstruct historical state. Prior round recorded "state hash stub" generically; the NEW finding is the governance consequence: `state_anchor` in *blocks* is `compute_state_hash()` of the *pending* state at generation time (db_block.cpp:587-588, 721-727), and `validate_block_header` (db_block.cpp:1133-1139) verifies the PQ sig over it but **never recomputes the hash to compare** — the anchor is signature-protected but not state-verified, i.e. a witness can put any 32 bytes in `state_anchor` and the chain accepts it as long as the signature covers it. The anchor therefore provides tamper-evidence only against third parties, not against malicious/byzantine witnesses, and there is no API to check an anchor against state. If spec M.6 intends the anchor to let light clients verify state, that intent is not enforced.
HOW TO FIX: At block validation (non-skipped), recompute the state hash of the previous block and compare with the incoming `state_anchor` (or document the anchor as untrusted metadata and drop it from the signed digest). Implement historical reconstruction for the per-block API or remove `compute_state_hash_for_block`.
CONFIDENCE: HIGH on code behavior; MEDIUM on spec intent (M.6 text unavailable).

### F7 — HIGH — P2P message header adds a 9th byte (4-byte padded "version") breaking wire compatibility with all legacy peers, and the received version byte is never checked
FILE: libraries/net/include/graphene/net/message.hpp:38-64 (diff), libraries/net/message_oriented_connection.cpp:168-227, 23-53
WHAT (quote):
```cpp
// message.hpp (diff): struct message_header { ... uint8_t version; }  → sizeof becomes 9 (padding to 12 on wire paths? No: memcpy paths use sizeof(message_header))
// message_oriented_connection.cpp:202-212
          // PQ nodes send a version byte after the legacy header
          if (sizeof(message_header) > LEGACY_HEADER_SIZE)
          { ... _sock.read(buffer, sizeof(message_header) - LEGACY_HEADER_SIZE); ... }
```
and the constructor sets `version = P2P_PROTOCOL_VERSION_PQ` for **every** message built by a new node (message.hpp diff line: `version = P2P_PROTOCOL_VERSION_PQ;  // PQ nodes use protocol version 2`).
WHY: `sizeof(message_header)` is 12 with alignment (uint32+uint32+uint8+pad(3)) on x86-64; the code reads 8 legacy bytes then `sizeof-8` = 4 more bytes — for a *legacy peer* which sends exactly 8 header bytes then immediately message data, those next 4 bytes are the first 4 bytes of the message BODY, which this code consumes as version+padding and then throws away (`header_data_in_buffer = 0; data_offset = 0;` lines 219-232) — the first 4 bytes of every message from a legacy peer are silently discarded before the body is re-read from offset 0. Unless legacy peers happen to prefix bodies with 4 ignorable bytes (they do not: `send_message` on an old node writes exactly 8 header bytes then data), every cross-version connection corrupts framing. Additionally, the received `m.version` is never compared against anything (only default-assigned at line 200); the spec's `wrong_format_transaction_is_rejected_by_peer` behavior has no hook here. This is a network-fork at handshake: pre-HF nodes cannot talk to post-HF nodes at all on the message layer (independent of the stcp layer, which still works since it's length-prefix-free). Note BUFFER_SIZE=16 and `static_assert(BUFFER_SIZE >= sizeof(message_header))` (line 173) — 16>=12 passes, but `leftover = BUFFER_SIZE - sizeof(message_header)` = 4 bytes of the *body* are then copied into `m.data` start on the PQ path but the legacy path branch (`else`) copies `BUFFER_SIZE - sizeof(message_header)` from a 16-byte buffer read of only 8 header bytes — reading uninitialized/underflowed buffer positions. This code path is very likely broken in both directions.
HOW TO FIX: Do not grow the on-wire header. Carry the version inside `hello_message.user_data` (already done via `pq_version`), and gate framing on negotiated state rather than `sizeof()`. If a header extension is mandatory, it must be negotiated per-connection before any non-hello message is framed.
CONFIDENCE: MEDIUM-HIGH (strong from code reading; not executed — the p2p_node_tests use `test_peer` in-memory injection, not real cross-version sockets, so this is not covered by tests).

### F8 — MEDIUM — `verify_account_authority_pq` API is a hand-rolled weight check, not a PQ verification — comment admits "For now"
FILE: libraries/app/database_api.cpp:2873-2918 (the "PQ-aware verify_authority" at 2885)
WHAT (quote):
```cpp
   // Use the PQ-aware verify_authority with the PQ signatures
   // We need to construct a pq_signature_store from the signers
   // For now, we create a minimal verification that checks if the PQ keys
   // have sufficient weight in the authority
   const auto* acnt = get_account_from_string(account_name_or_id);
   const authority* auth = &acnt->active;
   uint32_t total_weight = 0;
   for( const auto& k : auth->pq_key_auths.value )
   { if( signers.find( k.first ) != signers.end() ) { total_weight += k.second; ... } }
```
WHY: It never constructs a `pq_signature_store`, never verifies any ML-DSA signature, and answers "true" for *any* listed public key set whose weights meet threshold — i.e. it reports whether the keys COULD authorize, not whether a signature is valid, despite being the documented PQ counterpart of `verify_account_authority` (which does run real verification through `graphene::chain::verify_authority`). Also `uint32_t total_weight` accumulator contradicts the uint64 weight accumulator rule (weights are uint64 canonical); with the 65535-per-entry cap and uint32 sum this cannot overflow realistically, but it violates the letter of the "weight accumulator uint64" spec rule. Directly answers scope question 7: the 2885 PQ-aware verify does NOT handle `pq_signatures` at all, only signer key sets.
HOW TO FIX: Either rename to `check_pq_authority_weight` (honest) or implement properly: build a dummy transaction with a real `pq_signature_store` carrying the signers' (client-provided) signatures and call `verify_authority` with the store, matching the classical method's semantics.
CONFIDENCE: HIGH.

### F9 — MEDIUM — Wallet PQ memo `read_memo_pq` fails open across accounts via a global plaintext cache, and `sign_memo_pq` stores sent plaintext in the wallet file
FILE: libraries/wallet/wallet_sign.cpp:249-341; libraries/wallet/include/graphene/wallet/wallet_structs.hpp:224
WHAT (quote):
```cpp
// wallet_sign.cpp:287-291 (sign_memo_pq)
      // Store sender local plaintext copy (sender-read asymmetry mitigation),
      // keyed by the unique KEM ciphertext of this memo.
      fc::sha256 memo_key = fc::sha256::hash( env.kem_ct.data(), env.kem_ct.size() );
      self.my->_wallet.local_memo_store[ std::make_pair( to_account.get_id(), memo_key ) ] = memo;
```
```cpp
// wallet_sign.cpp:305-311 (read_memo_pq)
      fc::sha256 memo_key = fc::sha256::hash( env.kem_ct.data(), env.kem_ct.size() );
      for( const auto& [key, plaintext] : _wallet.local_memo_store )
      { if( key.second == memo_key ) return plaintext; }
```
WHY: (a) `local_memo_store` is a field of the persisted `wallet_data` (wallet_structs.hpp:224), so every sent PQ memo plaintext is saved into the wallet file on disk — a confidentiality regression versus classical memos where the sender can re-derive with their own key; nothing zeroizes these entries (only `_pq_memo_keys` is zeroized at wallet.cpp:1405-1408). (b) In `read_memo_pq`, the cache lookup matches ONLY on `memo_key` (hash of KEM ct), ignoring the account id half of the key — any memo in ANY wallet account with a colliding KEM-ct hash (or the same memo forwarded) returns the cached plaintext before key authentication is attempted; this is the "sender-can-read-its-own-sent-memo" mitigation implemented without authentication of *which* account. Practical risk is low (KEM ct is unique per memo), but it is a fail-open shortcut ahead of the fail-closed GCM path, contradicting "memo fail-closed" for this specific reader. The rest of the PQ memo path IS fail-closed and well-built (pq_memo.cpp:148-199: version, lengths, GCM open throws, checksum verify; envelope layout version||sender_ek||kem_ct||nonce||ct||tag matches spec).
HOW TO FIX: Match on the full pair (account_id, memo_key); store sent copies in a non-persisted in-memory map (or encrypt at rest); zeroize on lock like the decapsulation keys.
CONFIDENCE: HIGH on behavior; the security impact of (a) is a design choice to flag.

### F10 — MEDIUM — Conflicting activation constants confirmed at exact sites; `.hf` uses 2031 while net, chain_parameters floors, and tests use 2030 — re-verified (prior claim stands, with new evidence of test drift)
FILE: libraries/chain/hardfork.d/CORE_PQ_1.hf:4-6; libraries/net/node.cpp:1527-1528,1684; libraries/protocol/chain_parameters.cpp:9-14; tests/tests/wire_corpus_tests.cpp:302-306, 520-526
WHAT (quote):
```cpp
// CORE_PQ_1.hf:5
#define HARDFORK_BTS_PQ_1_TIME (fc::time_point_sec( 1924992000 )) // Jan 1 2031, midnight
```
```cpp
// node.cpp:1528
      user_data["pq_format"] = ... >= fc::time_point_sec(1893456000) ? "current" : "legacy";
```
```cpp
// chain_parameters.cpp:12  (comment says Jan 1 2030 for HARDFORK_BTS_PQ_1_TIME)
   static constexpr uint32_t PQ_HARDFORK_BTS_PQ_1_TIME_SEC = 1893456000u;
```
WHY (NEW inconsistency beyond the recorded constant conflict): `database::is_pq_serialization_active()` (db_block.cpp:123-133) uses `HARDFORK_BTS_PQ_1_TIME` (2031) as the time floor, `serialization_format_for_block` uses the same via `is_pq_serialization_active()`; but the P2P `pq_format` fingerprint (node.cpp:1528) and the parameter floors (chain_parameters.cpp) use the 2030 literal. So P2P peers advertise "current" format one year before the chain actually switches. Tests wire_corpus_tests.cpp:302 hard-codes `1893455999/1893456000` in comments ("HARDFORK_BTS_PQ_1_TIME is Jan 1 2030") — the test corpus will silently diverge when the .hf constant is corrected. Additionally `unblind_to_pq_account_evaluator` (confidential_evaluator.cpp:202) computes the exit window from `HARDFORK_BTS_PQ_1_TIME` (2031) while the transfer ladder uses the same constant, but chain_parameters floors use 2030 — the exit window can close (2031+window) before the ladder floors think sunset even began.
Also note BSIP_40.hf:4 defines `HARDFORK_BSIP_40_TIME` as the SAME 1893456000 (dummy date per its comment) — so BSIP-40 ops and PQ floors share a date literal; if BSIP-40 gets a real date first, the PQ floors silently move with it.
HOW TO FIX: One constant, one owner: make chain_parameters.cpp and node.cpp reference `HARDFORK_BTS_PQ_1_TIME.sec_since_epoch()` (include the generated hardfork header) instead of private literals; add a static_assert equality test.
CONFIDENCE: HIGH (all sites quoted).

### F11 — MEDIUM — Witness plugin: a PQ-registered witness without a locally configured PQ key silently produces classically-signed blocks — which `validate_block_header` rejects, causing missed blocks; no warning is emitted
FILE: libraries/plugins/witness/witness.cpp (diff, `maybe_produce_block`); libraries/chain/db_block.cpp:1130-1139
WHAT (quote):
```cpp
// witness.cpp (diff)
   auto pq_private_key_itr = _pq_private_keys.end();
   if( witness_pq_key.valid() )
   { pq_private_key_itr = _pq_private_keys.find( *witness_pq_key ); }
   chain::signed_block block;
   if( witness_pq_key.valid() && pq_private_key_itr != _pq_private_keys.end() )
   { block = db.generate_block( ..., pq_private_key_itr->second, ... ); }
   else
   { // Classical block signing only
      block = db.generate_block( ..., private_key_itr->second, _production_skip_flags ); }
```
```cpp
// db_block.cpp:1133-1139
      if( witness.pq_signing_key.valid() && is_pq_serialization_active() )
      { FC_ASSERT( !next_block.witness_pq_signature.value.sig().empty(), "PQ-registered witness produced a block without a PQ signature" ); ... }
```
WHY: This answers scope question 8 exactly: yes, the witness plugin falls back to classical-only signing when the on-chain witness object has a PQ key but the local node lacks the matching `pq-private-key`. The chain (db_block.cpp:1135) rejects the block once `is_pq_serialization_active()`. The witness keeps producing (and keeps getting rejected) with only an `elog` from push failures — self-DoS with no distinctive operator-facing message ("PQ signing key does not match..." is only asserted in the *PQ* overload when a key IS provided). Operators upgrading witnesses per the ladder will silently lose blocks. Also note `_witness_pq_key_cache` is refreshed on `refresh_witness_key_cache` only for witnesses in the cache's iteration set.
HOW TO FIX: When `witness_pq_key.valid()` but no local key matches, skip production and emit a loud, specific error (or refuse plugin start when a scheduled witness has an on-chain PQ key we cannot serve).
CONFIDENCE: HIGH.

### F12 — MEDIUM — `account_migrate_pq` is atomic only by undo-session; "replacement mapping" does NOT preserve per-key weights and only owner/active *optionals* apply — plus fee is flat regardless of op size
FILE: libraries/chain/account_evaluator.cpp:456-592; libraries/protocol/account.cpp:276-307
WHAT (quote):
```cpp
// account_evaluator.cpp:521-547 (do_apply)
   d.modify( *acnt, [&]( account_object& a ) {
      if( o.owner )
      { authority new_owner = *o.owner;
        if( o.migrate_address_auths )
        { new_owner.address_auths.clear();
          for( const auto& k : o.address_keys )
             new_owner.key_auths[ k.first ] = k.second; }
        a.owner = new_owner; }
      ...
```
WHY: (a) Atomicity: do_evaluate + do_apply run inside the standard evaluator undo session, so the earlier-round "non-atomic" concern is, at the consensus level, the same atomicity as every other evaluator (all-or-nothing per transaction); HOWEVER the registry upsert (lines 549-589) happens in the same apply — atomic. I therefore PARTIALLY CORRECT the prior "account_migrate_pq non-atomic" claim: within a single transaction it is atomic like all evaluators; what is missing is cross-operation coordination (e.g. a failing later op in the same trx rolls back the migration too, which is normal). (b) The address-key mapping check (lines 466-497) verifies only that `sum(address_auths weights) == sum(address_keys weights)` — it does NOT check per-key correspondence (there is none to check; the replacement keys are new keys by definition) and, critically, when BOTH owner and active contain address_auths, the SAME `o.address_keys` list is merged into BOTH owner and active (lines 525-530 and 536-541) — if owner had address auths {A:2} and active had {B:3}, a single `address_keys=[{K,5}]` satisfies the sum check for both and both authorities get K:5. Weight preservation is per-authority-sum, not per-entry; spec says "weights/thresholds preserved". (c) Fee: `calculate_fee` returns `k.fee` only (account.cpp:276-278) — `price_per_kbyte` in `fee_params_t` is dead: large authorities (up to maximum_authority_membership PQ keys, each 2592-byte ML-DSA key) pay a flat fee, a mild fee-dodging vector vs. account_update's per-kbyte pricing. (d) No fee is charged in the evaluator itself (standard `pay_fee` path handles it) — fee charging is present via the generic mechanism, contrary to any suspicion of a missing fee.
HOW TO FIX: Require separate replacement lists per authority (or at least refuse when both owner and active have address_auths and a single shared list would be double-applied); charge `price_per_kbyte` on packed size like account_update.
CONFIDENCE: HIGH.

### F13 — MEDIUM — Governance floors: last-PQ-family and ECDSA-sunset floors exist and are solid, but "protected-profile delay bypass" and "strand-funds" checks are partial
FILE: libraries/chain/committee_member_evaluator.cpp:102-166; libraries/chain/account_evaluator.cpp:282-293; libraries/chain/transfer_evaluator.cpp:103-115
WHAT (quote — the two solid floors):
```cpp
// committee_member_evaluator.cpp:110-112
      if( (cumulative & all_pq_schemes) == all_pq_schemes )
      { FC_THROW_EXCEPTION( pq_all_schemes_disabled, "Cannot disable all PQ signature schemes - at least one must remain enabled" ); }
```
```cpp
// :161-165
         if( proposed_deadline == 0 || proposed_deadline > current_deadline )
            FC_THROW_EXCEPTION( pq_ecdsa_reenable_prohibited, "Cannot extend or clear the PQ authority deadline after sunset; ..." );
```
WHY (gaps): (a) The strand-funds scan (:118-143) checks only `acnt.active`, never `acnt.owner` — an account whose *owner* authority's only PQ keys are of the newly disabled scheme is stranded for owner-level ops while passing the check. (b) The scan is O(all accounts) inside a committee-proposal evaluate — fine for a proposal, but it iterates the entire account index on the evaluation path; with millions of accounts this makes the proposal expensive to evaluate (each block it's included in while pending? No — evaluate runs at apply time once; acceptable but noteworthy). (c) Protected-profile "delay bypass": the owner-change refusal (account_evaluator.cpp:286-293) is an outright refusal, not a scheduled delay — there is NO delay mechanism at all ("they must be scheduled through the delay mechanism" but no such mechanism exists anywhere in the diff), so protected-profile accounts simply cannot ever change owner authority while the flag is on: a self-strand for the account if its owner keys are lost. (d) `recovery_commitment_evaluator::do_apply` (account_evaluator.cpp:654-676) is a no-op — it validates and then modifies nothing (the comment admits "In a full implementation, this would create a recovery_commitment_object"); the recovery path therefore cannot actually complete on-chain; combined with (c), an account that enabled a protected profile has NO working recovery: refuses owner change, recovery stores nothing. This materially amplifies prior round's "tag-80 recovery_commitment_operation" stub finding with the do_apply no-op and the closed-loop refusal.
HOW TO FIX: Include owner authority in the strand scan; implement the commitment object write in do_apply; implement the delay (proposal-based scheduling) or document refusal-only as the interim semantic.
CONFIDENCE: HIGH on (a),(c),(d) behavior; MEDIUM on spec's exact delay semantics.

### F14 — MEDIUM — Ext/fee append-only verified with one caveat: `authority` uses custom dual-format packers replacing the reflected path, and op tags 78/79/80 are correctly at the end
FILE: libraries/protocol/include/graphene/protocol/authority.hpp:186-270; libraries/protocol/include/graphene/protocol/operations.hpp:134-136; libraries/chain/include/graphene/chain/hardfork_visitor.hpp:69-72, 112-114; chain_parameters.hpp:191-207
WHAT (quote):
```cpp
// operations.hpp:134-136
            /* 78 */ unblind_to_pq_account_operation,
            /* 79 */ account_migrate_pq_operation,
            /* 80 */ recovery_commitment_operation
```
```cpp
// hardfork_visitor.hpp:113
   visit() { return HARDFORK_BTS_PQ_1_PASSED(now); }
```
FINDINGS: (a) Ops 78/79/80 appended at end of the static_variant — append-only OK; gated as a group by `pq_ops` typelist → `HARDFORK_BTS_PQ_1_PASSED(now)` — so pre-HF they are refused (proposal_evaluator.cpp:349-351 confirms unblind refuses until HF). BUT note the task said "tags 78/79 only" for migration ops while recovery_commitment is tag 80 — the code gates all three on the same hardfork; if the spec intends tag 80 for Fork 2 (protected profile), gating it on BTS_PQ_1 rather than a later fork date is the NEW inconsistency to flag. (b) chain_parameters ext fields are appended after the four legacy ones (market_fee_network_percent, maker_fee_discount_percent) — order in FC_REFLECT (chain_parameters.hpp:191-207) matches declaration order; append-only OK; extension<ext> uses implicit tags 0..14 in declaration order — new PQ fields occupy tags 4..14, appended at the end — append-only OK. (c) `fee_schedule` is keyed by `fee_params_t` flat_set lookup, not by tag index — so adding `fee_params_t` for new ops is append-only by construction; but NOTE: there is **no `fee_helper` specialization and no default parameter entry** for ops 78/79/80 in fee_schedule.hpp — the generic `fee_helper::cget` FC_ASSERTs `itr != parameters.end()` (fee_schedule.hpp:42-45). A chain that activates the HF without the committee first publishing a fee schedule containing the three new `fee_params_t` entries will throw on the first migrate/unblind/recovery op ("No fee parameters for operation") — the ops are unusable until a committee fee-schedule update lands. Genesis default fee schedule (db_genesis) does not add them (grep found no default_parameters additions). This is a deployment-order hazard, and `operation_fee_schedule_matches_shared_corpus` (spec test name) does not exist (see F16).
HOW TO FIX: Add default `fee_params_t` entries to the built-in default fee schedule (as ticket/htlc helpers do via fee_helper specializations returning static dummies), or guarantee a fee-schedule update is promoted at/ before activation.
CONFIDENCE: HIGH on absence of entries (grep); MEDIUM on whether genesis JSON in this repo includes them (not verifiable without the genesis file's fee section — flagged UNVERIFIED in report tail).

### F15 — LOW — `get_key_references_pq` indexes PQ keys by SHA-256 of packed bytes while `account_migrate_pq`'s registry stores a SHA-384 fingerprint — two unrelated key-identity schemes in one PR
FILE: libraries/app/database_api.cpp:464-500; libraries/chain/account_object.cpp:138-150; libraries/chain/account_evaluator.cpp:549-588
WHAT (quote):
```cpp
// database_api.cpp:482
      fc::sha256 key_hash = fc::sha256::hash( fc::raw::pack( key ) );
      ... refs.account_to_pq_key_hash_memberships
```
```cpp
// account_evaluator.cpp:558-568
      EVP_DigestInit_ex( ctx, EVP_sha384(), nullptr );
      ... std::string fingerprint = ss.str();
```
WHY: The membership index (account_object.cpp) SHA-256-hashes `fc::raw::pack(key)` — note the pack depends on thread-local pq_format state (a `pq_gated`-free struct, so stable), while the registry uses a direct SHA-384 over `key.data()` (raw bytes only, no tag). Neither matches `pq_public_key_type::key_id()` (SHA-256 over tag||data per pq_key.cpp's `pq_key_id`). Three identity functions for the same key across one codebase increases the chance a future refactor mismatches one; also the migrate evaluator hand-rolls OpenSSL EVP hashing inline instead of using a shared helper (compile/style risk, plus the SHA-384 choice conflicts with the SHA-256 key_id used in signatures' key_ref).
HOW TO FIX: Standardize on `pq_key_id()` (tag||data SHA-256) for all membership/registry identities.
CONFIDENCE: MEDIUM (behavioral impact low; consistency argument).

### F16 — MEDIUM — Spec-named AX-R tests largely absent; existing equivalents are weaker, several are near-tautologies; wire corpus tests hard-code an absolute foreign path
FILE: tests/tests/* (see below); tests/tests/wire_corpus_tests.cpp:35
WHAT (quote):
```cpp
// wire_corpus_tests.cpp:34-36
static boost::property_tree::ptree load_case( int id )
{ ... std::string path = "/workspace/repos/bitshares-core/tests/fixtures/wire/cases.json"; ... }
```
Per-name audit of the spec's test list (existence by EXACT name, then closest real equivalent):
- legacy_bytes_unchanged — EXISTS (pq_gated_fields_tests.cpp:12 comment name; cases from line 14) but the assertions are weak: `BOOST_CHECK_EQUAL( packed.size(), fc::raw::pack_size( a ) )` — pack vs pack_size of the SAME object in the SAME format is a near-tautology (both go through the same format switch); it does NOT compare against frozen legacy byte constants from a shared corpus. The two strong cases are account_options_pq_memo_key_legacy_unchanged and account_options_pq_protected_profile_legacy_unchanged (lines 122-180), which DO assert byte-for-byte equality with/without the PQ field under legacy — those are real.
- transaction_id_is_keyed_by_format — EXISTS (wire_corpus_tests.cpp:261) but asserts only `BOOST_CHECK_NE( id, transaction_id_type() )` three times: it never asserts legacy_id != current_id, the actual property named. TAUTOLOGY-CLASS.
- unset_parameter_before_the_floor_stays_legacy / unset_parameter_after_the_floor_is_current — MISSING entirely (no test drives serialization_format_for_block across an unset→set parameter transition with real bytes).
- pq_serialization_latch — partially covered: wire_corpus_tests.cpp:339-355 (getters only — set/get a bool, no chain behavior) and activation_tests.cpp (committee_cannot_clear_serialization_latch, maintenance_promotion_stamps_the_activation_height — these two are real chain-level tests).
- both_peers_derive_the_same_key — closest: p2p_node_tests.cpp:1156 both_peers_derive_same_key — but it only asserts the responder sends connection_accepted with a non-empty pq_memo_key; it never derives/compares a session key on both sides (the test_peer never runs the KEM). MISCHARACTERIZED vs its name.
- quoted_fee_matches_the_fee_the_chain_charges — MISSING (no test compares API-quoted fee incl. PQ signature-data fee with what _apply_transaction charges).
- weight_sum_above_65535_does_not_wrap — closest: weight_accumulator_tests.cpp:18 authority_with_weight_sum_above_65535_is_possible — real assertions on is_impossible/threshold and required-signature selection. GOOD (name differs).
- third_party_client_discovers_required_pq_keys — MISSING.
- hybrid_with_wrong_pq_leg_is_rejected — closest: pq_authority_tests.cpp:47 hybrid_wrong_pq_leg_rejected — but it only constructs a store with a size-correct hybrid blob and checks `store.size()==1 && has_key_ref` — it NEVER calls any verification, so nothing about a "wrong leg" is asserted. TAUTOLOGY (and masks F4).
- all_mixed_chain_reports_zero_migrated — EXISTS (pq_authority_classification_tests.cpp) per grep; classification-level.
- over_length_rejected_before_verify — closest: pq_authorization_tests.cpp over_length... (store-level cap test) — matches the store cap, not the "before verify" ordering at check_authority.
- tampered_memo_is_rejected — covered as tampered_aead_ciphertext_fails_closed / tampered_kem_ciphertext_fails_closed / wrong_key_fails_closed (pq_memo_tests.cpp:62-103) — REAL, good.
- weak_password_is_rejected_for_high_tier, light_and_high_tiers_produce_different_seeds, same_password_different_accounts_produce_different_seeds — MISSING (no tests reference tiers/seeds; pq_brainkey_tests.cpp covers BSIP-138 fixture seeds only).
- snapshot_plus_anchor_reaches_full_replay_head, two_serializers_agree_on_mainnet_snapshot — MISSING (no test replays a snapshot to head with anchor comparison; state_hash_tests.cpp tests hash properties on fixtures, e.g. state_hash_at_hardfork_boundary, not a two-serializer mainnet agreement).
- sender_can_read_its_own_sent_memo — MISSING as a test (the wallet feature exists via local_memo_store, untested in tests/).
- invalid_pq_key_syntax_is_rejected — covered under different names (pq_key_string_tests.cpp: prefix/tag mismatch, wrong length, bad checksum, unknown prefix — REAL).
- stale_tag_comment_is_rejected — MISSING.
- wrong_format_transaction_is_rejected_by_peer — closest: legacy_peer_refused_when_required (p2p_node_tests.cpp:1288) — that's about a peer without PQ keys when pq_required=true, not about a transaction serialized in the wrong format being rejected. PARTIAL.
- pq_format_fingerprint — MISSING as a test of a stable fingerprint value; node.cpp computes `pq_format` in user_data but no test pins bytes.
- operation_fee_schedule_matches_shared_corpus — MISSING; and no fee_params defaults exist for 78/79/80 (F14).
Also: wire_corpus_tests does NOT exercise both formats for every case — cases 1/2/9 round-trip under whatever the ambient thread-local format is at test runtime (default legacy) and only cases 12/13 explicitly cover both; the "corpus" is read from an absolute path `/workspace/repos/...` that does not exist in this checkout (tests cannot run as-is here; would FAIL at load_case).
Disabled/`#if 0`: none in PQ tests (only a pre-existing block_tests comment and fee_tests comment, both upstream); `#if 0` found only in message_oriented_connection.cpp (pre-existing logging block).
HOW TO FIX: Add the missing named tests; convert tautologies to byte-pinned assertions against the shared corpus; load cases.json relative to CMAKE_SOURCE_DIR.
CONFIDENCE: HIGH (all quoted; presence/absence grep-verified).

### F17 — LOW/INFO — stcp AES-256-GCM record layer: counter nonce construction is sound in isolation but the receive path does not enforce the counter, and the "rekey interval" does not exist
FILE: libraries/net/stcp_socket.cpp:84-112 (read), 156-200 (write), 251-265 (rekey); libraries/net/include/graphene/net/stcp_socket.hpp:82-100
WHAT (quote):
```cpp
// stcp_socket.cpp:158-163 (writesome)
      std::array<unsigned char, 12> nonce;
      memcpy( nonce.data(), &_send_nonce_counter, 8 );
      memset( nonce.data() + 8, 0, 4 );
      ... box.nonce.assign( nonce.begin(), nonce.end() );
```
```cpp
// readsome: nonce taken from the wire (nonce_buf) and passed to aes_256_gcm_open; _recv_nonce_counter++ is incremented but never COMPARED to the received nonce.
```
WHY: Answers scope 11: nonce is an 8-byte little-endian counter zero-padded to 12 — no random component, no direction byte, no key-epoch salt. Since each connection derives a fresh session key via ML-KEM (node.cpp derive_p2p_session_key), a per-connection counter starting at 0 is acceptable against cross-connection reuse; within a connection, AES-GCM with a monotonically increasing counter is the standard construction, and 2^64 records before wrap is out of reach. Two real weaknesses: (a) the receiver trusts the wire nonce rather than its own counter — a malicious peer can replay a record (GCM will verify fine, since nonce+ct+tag all replayed); there is no sequence enforcement (`_recv_nonce_counter` is maintained but unused for validation), so the record layer alone gives integrity but no replay protection — replay defense rests entirely on upper-layer message dedup, which exists for blocks/transactions (by id) but NOT for e.g. address_message / sync items. (b) There is no rekey interval at all: `rekey_with_pq_secret` is called exactly once per connection at handshake (node.cpp:2228, 2377); "rekey interval" from the spec is unimplemented. (c) Minor: both directions derive the same session key (node.cpp passes the same pq_session_secret to rekey on both sides) and both counters start at 0 — the two directions share key+counter space. Since each side encrypts with its own socket object's _send counter, and GCM nonce reuse needs the same key AND same nonce: both sides use key K with nonce counter=0 for their first record → same key, same nonce, two different plaintexts in opposite directions = a genuine GCM nonce-reuse (2-record) conflict, exposing the XOR of the first plaintexts and allowing forgery on the first records. This is REAL: unless derive_p2p_session_key folds direction in (it takes transcript but not a direction tag per the call sites — both sides call with identical argument lists), the first record each way collides on (K, nonce=0), and in fact record N collides in both directions for every N. EQUAL NONCE UNDER THE SAME KEY ACROSS DIRECTIONS = catastrophic GCM invariant violation.
HOW TO FIX: Derive direction-specific keys (K_init2resp, K_resp2init) or include a direction byte in the nonce; enforce receiver-side counter equality (reject replays); add periodic rekey if spec requires.
CONFIDENCE: MEDIUM-HIGH on the cross-direction collision — the call sites show both peers pass identical argument vectors to derive_p2p_session_key and both rekey with the same `pq_session_secret`; the fc internals (pinned unreachable) could theoretically fold in something directional, so the final confirmation is UNVERIFIED, but the visible code gives both directions the same key object and same starting counter.

### F18 — LOW — `create_block_tasks` analog: `precompute_parallel` calls `get_signature_keys` (which throws on invalid classical sigs) but has no PQ precompute — PQ signature verification stays on the critical block-push path
FILE: libraries/chain/db_block.cpp:1176-1237
WHAT (quote):
```cpp
// _precompute_parallel, lines 1189-1191
      if( 0 == (skip&skip_transaction_signatures) )
         trx->get_signature_keys( get_chain_id() );
```
WHY: The parallel precompute pipeline (used on block push) precomputes sizes, ids, and classical key recovery — but does not pre-verify `pq_signatures` (the expensive ML-DSA verification, ~1ms each, ~4627B sigs). Post-activation, every block's PQ signatures verify serially inside `_apply_transaction` on the block-push critical path; with maximum_signature_data_size unset (unlimited per F5) a block can carry megabytes of PQ signature data that nodes must verify serially before the next block. This is the performance/DoS counterpart of the byte-budget finding (F5) and of prior round's "per-tx byte budget" item — new evidence: no parallel PQ verify hook exists.
HOW TO FIX: Add a `verify_pq_signature` task to `_precompute_parallel` (fc::do_parallel per transaction), and make the byte budget default-on.
CONFIDENCE: HIGH.

### F19 — INFO — snapshot plugin: pre-HF snapshot → post-HF restore works only because objects serialize through the same pq_gated machinery; but the snapshot's own anchor/signature is off-chain (file), not consensus
FILE: libraries/plugins/snapshot/snapshot.cpp (diff: OPT_PQ_SIGNING_KEY, OPT_PQ_SIGNATURE_TO)
WHAT: Snapshot PQ signing writes an ML-DSA-87 signature to a local file via `--snapshot-pq-signature-to`. The snapshot serialization itself goes through the standard object packers (no `scoped_pq_format` found in snapshot.cpp — objects pack under ambient format; snapshots taken pre-HF pack legacy bytes; restoring post-HF reads them back through the same authority unpacker that calls `legacy_to_canonical()`), so cross-epoch restore is structurally supported: `authority::unpack` legacy branch (authority.hpp:223-230) rebuilds canonical fields. VERIFIED OK. The signature is an operator convenience, not part of consensus. No finding beyond noting no format marker is embedded in the snapshot file itself (a pre/post-HF snapshot is indistinguishable); restore relies solely on the data being self-describing. LOW risk.
CONFIDENCE: MEDIUM (did not execute a restore).

---

## VERIFIED PASS (file:line)

- Ops 78/79/80 appended at end of static_variant, tag order preserved — operations.hpp:134-136.
- Ops gated by HARDFORK_BTS_PQ_1_PASSED via pq_ops typelist — hardfork_visitor.hpp:69-72,112-114; unblind additionally refused pre-HF in proposals — proposal_evaluator.cpp:349-351.
- chain_parameters ext fields appended after legacy entries, tags 4..14 in declaration order — chain_parameters.hpp:191-207 (append-only OK).
- `pq_serialization_active` one-way latch: cannot clear once set — committee_member_evaluator.cpp:81-90; `pq_emergency_sunset` one-way latch — :92-100; both with dedicated exception types; chain-level tests exist (governance_invariant_tests.cpp:243, wire_corpus_tests.cpp:508-518).
- Cannot disable all PQ families (cumulative OR semantics, catches staged disable) — committee_member_evaluator.cpp:105-113; validate() also enforces at parameter level — chain_parameters.cpp:126-134.
- ECDSA re-enable prohibition after sunset (extend/clear refused) — committee_member_evaluator.cpp:146-166.
- Deadline floors: pq_authority_deadline ≥ activation+2y, pq_witness_deadline ≥ activation+6mo, 0-means-unset handled for authority deadline (0 valid) — chain_parameters.cpp:136-147 (witness deadline lacks the 0-means-unset exemption — a `pq_witness_deadline=0` is rejected by the floor check; see note under F5-adjacent, LOW).
- Blind/CA ops (transfer_to_blind, transfer_from_blind, blind_transfer) refused once `is_pq_serialization_active()` — confidential_evaluator.cpp:38-40, 88-90, 136-138 (BSIP-141 deprecation implemented; note it gates on serialization-active, not on HARDFORK_BTS_PQ_1_PASSED, so an early latch kills blind ops too — consistent with "exit window" design).
- `unblind_to_pq_account` exit window enforced (default 365d from activation, parameter-configurable) — confidential_evaluator.cpp:197-204; op validates inputs/commitments — confidential.cpp:142-158.
- account_migrate_pq: refuses address_auths unless `migrate_address_auths=true` (both protocol validate and evaluator) — account.cpp:291-299, account_evaluator.cpp:466-497; weight-sum equality between address_auths and replacement keys enforced — account_evaluator.cpp:471-496; thresholds preserved (authority copied wholesale, `is_impossible` refused) — :480,498; atomic within evaluator undo session (correcting prior characterization; see F12 for the real gaps).
- account_migrate_pq requires PQ keys in owner/active post-sunset — account_evaluator.cpp:505-512.
- Protected-profile owner-change refusal while flag on — account_evaluator.cpp:282-293; vault-mode outgoing transfer refusal — transfer_evaluator.cpp:103-115; profile validation (≤7 guardians, light excludes guardians, vault requires guardians) — account.cpp:168-176, wire_corpus_tests.cpp:449-479.
- Classical-recipient transfer refusal post-deadline IMPLEMENTED (spec §sunset behavior present) — transfer_evaluator.cpp:86-101 (deadline source wrong → F2).
- Witness descheduling of non-PQ witnesses at witness deadline (default activation+182d) — db_maint.cpp:231-246.
- `get_pq_sunset_deadline` emergency path returns 1 (immediate) and 0-means-unset honored in the db_block guard (guard refuses to treat 0 as 1970) — chain_parameters.cpp:208-215, db_block.cpp:1009-1015.
- API surface: ONLY additions vs base — get_key_references_pq, get_required_signatures_pq, get_potential_signatures_pq, verify_account_authority_pq, get_pq_migration_stats, create_witness_pq, update_witness_pq, get_registry_entry; ZERO removed methods; zero renamed; zero changed arities on existing methods (diff of database_api.hpp shows no `-` method lines; api_arity_tests.cpp pins the new arities via static_assert, though it tests the *shape* with lambdas, not the real methods — weak but harmless).
- get_required_signatures_pq / get_potential_signatures_pq delegate to real transaction methods with proper auth lookups — database_api.cpp:2624-2650.
- get_key_references_pq enforces the api-helper-indexes plugin requirement and the configured key limit — database_api.cpp:464-472.
- Weight accumulator in check_authority/is_impossible is uint64 — transaction.cpp:197-199, authority.hpp:58-72; witness/committee threshold rebuilds use uint64 setters — db_maint.cpp:278-302, 387-411.
- PQ memo envelope: version byte, exact length checks on parse, fail-closed GCM open, authenticated SHA-256 checksum, ML-KEM-1024, HKDF-SHA-384 with domain-separated context binding sender_ek||recipient_ek||kem_ct — pq_memo.cpp:81-105, 148-199. Layout: version||sender_ek(1568)||kem_ct(1568)||nonce(12)||ct||tag(16).
- Wallet PQ memo path exists (sign_memo_pq/read_memo_pq/import_pq_memo_key/export_pq_memo_key) and read path is fail-closed on key exhaustion — wallet_sign.cpp:229-341; wallet.cpp:580-598; decapsulation keys zeroized on lock — wallet.cpp:1405-1408 (gaps in F9).
- witness_pq_signature optional requirement enforced at validate_block_header once serialization active (a PQ-registered witness MUST PQ-sign) — db_block.cpp:1130-1139; block PQ digest binds header + classical witness sig + PQ key id with BTS-PQ-BLOCK/v1 domain, state_anchor deliberately included, pq sig cleared before digesting — block.cpp:88-141; dual-backend verification required — block.cpp:142-152.
- State hash excludes 1.11/2.7/2.8/2.9 per BSIP-145 exclusion table (note: task brief said 1.11/2.7/2.9; code also excludes 2.8 block_summary per the BSIP-145 table comment — matches the BSIP, stricter than the brief) — db_block.cpp:1256-1261; hashed under forced current format with chain-id domain — :1264-1277.
- Replay/fork-block format handling: every apply path wraps in `scoped_pq_format(serialization_format_for_block(block_num))` — db_block.cpp:223, 257, 273, 477, 606, and fork-switch loops :225-246, 255-266; block_database reads/writes via injected format provider wired to the same function — db_management.cpp:204, block_database.cpp:46-53.
- transaction id and block id caches are format-keyed (recompute on format change) — transaction.cpp:76-88, block.cpp:53-61.
- message version-gating of format fingerprint advertised in hello user_data ("pq_format", "pq_version", "pq_required", PQ transcript sig checked when required) — node.cpp:1526-1556, 1664-1699.
- Key-confirmation HMAC verified on receive and MISMATCH ONLY LOGGED (fail-open confirmed — but that item was already recorded last round as "P2P key confirmation unverified on receive"; behavior unchanged at message_oriented_connection.cpp:263-286).
- db_notify: impacted-account visitors added for unblind_to_pq_account, account_migrate_pq, recovery_commitment — db_notify.cpp:271-277, 405-412; registry_object case added to get_relevant_accounts — :591-592; account_member_index extended with PQ-key-hash memberships maintained on insert/remove/modify — account_object.cpp:138-150, 168-304 (so account_history/elasticsearch receive PQ keys via the full serialized op; plugins serialize through the same packers — no separate PQ handling needed, no raw-pack-without-scope divergence found in the plugin diffs).
- account_migrate_pq / recovery_commitment / unblind wire formats reflected and declared — account.hpp:417-421, confidential.hpp:316-327.
- No fee is silently skipped: account_migrate_pq carries a standard fee + fee_payer; unblind pays standard fee (flat only — see F12c).
- No `#if 0`, no disabled PQ tests; no NOT_IMPLEMENTED in PQ paths; "for now" occurrences limited to F8 (database_api.cpp:2888) and the F6 stub comment (db_block.cpp:1301) and transfer_evaluator.cpp:106 ("added separately" re guardian quorum).

## UNVERIFIED (with reason)

- fc internals (pq_dual_verify, mldsa sizes, aes_gcm_seal nonce handling, derive_p2p_session_key direction handling) — fc pin unreachable (AR8-001). In particular F17's cross-direction nonce collision cannot be closed without reading derive_p2p_session_key.
- Whether genesis JSON shipped with the release contains fee_params for ops 78/79/80 (F14) — genesis file not in repo scope checked; default-parameters code path shows no additions.
- Compile-risk of core→fc PQ API calls: all call sites use fc:: types consistently (mldsa87_public_key(std::vector<char>), pq_dual_verify(pk, vector, vector), ML_DSA_87_* size macros, HYBRID_SIGNATURE_SIZE, mlkem functions) — no size/type mismatch visible in core, but actual signatures unverifiable without fc headers (cannot confirm e.g. `fc::sha256::data_size()` vs `fc::hmac_sha256::data_size()` usage at node.cpp:2241-2243 compiles; marked compile-risk-unverifiable).
- Exact spec text for §4.12 "value", M.6 anchor semantics, and the protected-profile delay — spec document not in repo; judgments based on the task brief's normative list.

## PER-AREA GO/NO_GO

1. db_block.cpp sweep — NO_GO (F1 sunset guard hollow under skip flags; F6 anchor unverified against state; F18 no parallel PQ verify; pass items listed).
2. account_evaluator migrate_pq / unblind — NO_GO (F12 mapping double-apply + flat fee; F13 recovery do_apply no-op; atomicity concern from last round partially corrected).
3. transfer/confidential evaluators — NO_GO (F2 wrong deadline source for the recipient refusal; BSIP-141 refusal itself implemented correctly).
4. committee/chain_parameters governance — NO_GO (F5 unbounded new parameters incl. fee brick + budget=0 unlimited + exit-window=0; F13 owner not scanned in strand check).
5. chain_parameters ext layout — GO (append-only, tags 4..14, getters complete).
6. db_maint/db_notify/account_object — GO with note (F3 dead witness loop; deschedule logic itself sound).
7. database_api — NO_GO (F3 metric wrong; F8 fake PQ verify; surface additions otherwise clean, arities frozen).
8. wallet + witness plugin — NO_GO (F9 wallet memo cache persistence/cross-account shortcut; F11 silent classical fallback self-DoS).
9. tests — NO_GO (F16: majority of spec-named AX-R tests missing; 3 named tests are tautologies; corpus path broken in this environment).
10. hardfork visitor + .hf — GO with F10 reservation (gating correct; constants conflict documented).
11. libraries/net — NO_GO (F7 header framing breaks cross-version peers; F17 GCM same-key-same-nonce both directions + no replay enforcement + no rekey interval).
12. block_database/snapshot/plugins — GO (format-provider wiring complete; snapshot cross-epoch restore structurally sound; F19 note).
13. fee schedule — NO_GO (F14: no default fee_params for 78/79/80 → ops unusable until committee acts; append-only itself OK).
14. hygiene — GO (no hidden stubs beyond the quoted ones; all stubs are honestly commented).
