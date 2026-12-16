#!/usr/bin/env python3
"""Enrich batch 3 of open TODO items with implementation context."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# --- Arena R3-CA-01: disabled_pq_schemes enforcement ---
old = "- [ ] Arena R3-CA-01 [Arena CRITICAL crypto-agility] — last-PQ-family floor ineffective: rejects only when all 4 tag bits set (0x0F); tag 1 (reserved ML-DSA-65) + tag 3 (commitment) count, so disabling tags 0,1,2 (every signature family) passes. Fix: approved value-bearing set = tag 0 only; reject any cumulative disabled set intersecting it. <difficulty-8>"
new = """- [ ] Arena R3-CA-01 [Arena CRITICAL crypto-agility] — last-PQ-family floor ineffective: rejects only when all 4 tag bits set (0x0F); tag 1 (reserved ML-DSA-65) + tag 3 (commitment) count, so disabling tags 0,1,2 (every signature family) passes. Fix: approved value-bearing set = tag 0 only; reject any cumulative disabled set intersecting it. INVESTIGATION: Core pq_signature_store::add and committee evaluator check disabled_pq_schemes but only reject when all 4 tags disabled. ML-DSA-87 (tag 0) is the only value-bearing signature family; tags 1 (reserved), 2 (SLH-DSA), 3 (commitment) are not usable for signatures. Disabling tags 0,1,2 should reject because it removes the only signature family. Fix: (1) Core: define value-bearing set = {tag 0}; reject any disabled set intersecting it; (2) Core: pq_signature_store::add rejects envelopes with disabled tag; (3) Core: authority updates reject PQ keys with disabled tags; (4) Add unit test: disabling tag 0 rejects; disabling tags 1,2,3 only allows tag 0. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-CA-01 enriched")
else:
    print("Arena R3-CA-01 NOT found")

# --- Arena R3-KR-01: account_migrate_pq address_auths check ---
old = "- [ ] Arena R3-KR-01 [Arena CRITICAL pqc-key-backup-recovery] — account_migrate_pq checks new authority's address_auths, never the account's current owner/active; do_apply replaces wholesale → co-signer dropped silently. Fix: read acnt->owner/acnt->active; refuse when non-empty address_auths && !migrate_address_auths (pq_migration_address_auths_present). <difficulty-8>"
new = """- [ ] Arena R3-KR-01 [Arena CRITICAL pqc-key-backup-recovery] — account_migrate_pq checks new authority's address_auths, never the account's current owner/active; do_apply replaces wholesale → co-signer dropped silently. Fix: read acnt->owner/acnt->active; refuse when non-empty address_auths && !migrate_address_auths (pq_migration_address_auths_present). INVESTIGATION: Core account_migrate_pq_evaluator::do_apply reads new authority from operation but never compares against account's current owner/active. Co-signers on current authority can be silently dropped. Fix: (1) Core: read acnt->owner and acnt->active from database; (2) If current authority has non-empty address_auths and migrate_address_auths is false, reject; (3) If migrate_address_auths is true, verify each current address maps to a replacement key; (4) Preserve co-signers not being replaced. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-KR-01 enriched")
else:
    print("Arena R3-KR-01 NOT found")

# --- Arena R3-KR-02: migrate_address_auths verification ---
old = "- [ ] Arena R3-KR-02 [Arena CRITICAL pqc-key-backup-recovery] — with migrate_address_auths=true, only sums weights match; never verifies each current address equals derived address of a replacement key; same address_keys applied to both owner+active. Fix: derive-address containment check per authority; empty replacement address_auths; per-authority key sets; weights preserved. <difficulty-8>"
new = """- [ ] Arena R3-KR-02 [Arena CRITICAL pqc-key-backup-recovery] — with migrate_address_auths=true, only sums weights match; never verifies each current address equals derived address of a replacement key; same address_keys applied to both owner+active. Fix: derive-address containment check per authority; empty replacement address_auths; per-authority key sets; weights preserved. INVESTIGATION: Core account_migrate_pq_evaluator::do_apply with migrate_address_auths=true only checks weight sums, not that each current address is derivable from a replacement key. Same replacement list applied to both owner and active. Fix: (1) Core: for each current address_auth, verify it equals derived address of a replacement key; (2) Core: separate owner/active replacement address_auths; (3) Core: preserve weights per authority; (4) Add unit test: address_auths containment check; (5) Add unit test: per-authority replacement sets. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-KR-02 enriched")
else:
    print("Arena R3-KR-02 NOT found")

# --- Arena R3-KR-03: recovery_commitment empty do_apply ---
old = "- [ ] Arena R3-KR-03 [Arena Important pqc-key-backup-recovery] — recovery_commitment_operation recovery_key is classical (inverted assert message); do_apply is empty d.modify() (stores nothing); acceptance of no-recovery-key for full profile. Fix: remove/replace recovery_key with PQ key; dual-family hash commitment; implement do_apply storage + contest window; correct assert. <difficulty-7>"
new = """- [ ] Arena R3-KR-03 [Arena Important pqc-key-backup-recovery] — recovery_commitment_operation recovery_key is classical (inverted assert message); do_apply is empty d.modify() (stores nothing); acceptance of no-recovery-key for full profile. Fix: remove/replace recovery_key with PQ key; dual-family hash commitment; implement do_apply storage + contest window; correct assert. INVESTIGATION: Core recovery_commitment_evaluator::do_apply is empty no-op — stores nothing. recovery_key field is classical not PQ. Assert message is inverted (says "must not have recovery key" when it should require one). Fix: (1) Core: replace recovery_key with PQ key (pq_public_key_type); (2) Core: implement do_apply to store commitment with contest window; (3) Core: correct assert message; (4) Core: reject no-recovery-key for full profile; (5) JS/Python: update recovery_commitment operation serialization. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-KR-03 enriched")
else:
    print("Arena R3-KR-03 NOT found")

# --- Arena R3-PV-01: PQ leg circular digest ---
old = "- [ ] Arena R3-PV-01 [Arena CRITICAL pqc-protocol-variant] — PQ leg signed over SHA-256(chain_id || pack(signed_transaction)) including signature vectors (circular), no domain separation, no key-id binding. Spec digest: SHA-256(\"BTS-PQ-HYBRID/v1\" || chain_id || tx_digest || classical_sig || key_id). Fix: signature-free tx_digest + hybrid_leg_digest; record in BSIP-147. <difficulty-8>"
new = """- [ ] Arena R3-PV-01 [Arena CRITICAL pqc-protocol-variant] — PQ leg signed over SHA-256(chain_id || pack(signed_transaction)) including signature vectors (circular), no domain separation, no key-id binding. Spec digest: SHA-256(\"BTS-PQ-HYBRID/v1\" || chain_id || tx_digest || classical_sig || key_id). Fix: signature-free tx_digest + hybrid_leg_digest; record in BSIP-147. INVESTIGATION: Core PQ signing digest includes the full signed_transaction (circular — signatures included in what they sign). No domain separation string. No key_id binding. BSIP-147 specifies: SHA-256(\"BTS-PQ-HYBRID/v1\" || chain_id || tx_digest || classical_sig || key_id). Fix: (1) Core: compute signature-free tx_digest; (2) Core: hybrid_leg_digest = SHA-256(\"BTS-PQ-HYBRID/v1\" || chain_id || tx_digest || classical_sig || key_id); (3) Core: sign PQ leg over hybrid_leg_digest; (4) JS/Python: implement same digest construction; (5) Cross-repo test vector. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-PV-01 enriched")
else:
    print("Arena R3-PV-01 NOT found")

# --- Arena R3-PV-09: pq_authority_tests vacuum ---
old = "- [ ] Arena R3-PV-09 [Arena CRITICAL pqc-protocol-variant] — pq_authority_tests.cpp cases never call verify_authority/check_authority; only assert store.has_key_ref/store.size; key_ref computed without tag byte. Vacuous suite. Fix: rewrite cases against sign_state/verify_authority with real ML-DSA-87 signatures; assert accept/reject per scenario. <difficulty-8>"
new = """- [ ] Arena R3-PV-09 [Arena CRITICAL pqc-protocol-variant] — pq_authority_tests.cpp cases never call verify_authority/check_authority; only assert store.has_key_ref/store.size; key_ref computed without tag byte. Vacuous suite. Fix: rewrite cases against sign_state/verify_authority with real ML-DSA-87 signatures; assert accept/reject per scenario. INVESTIGATION: Core pq_authority_tests.cpp only tests store internals (has_key_ref, size), not actual authority verification. key_ref computed without tag byte → wrong key matching. Fix: (1) Core: rewrite tests to call verify_authority/check_authority with real ML-DSA-87 signatures; (2) Core: key_ref must include tag byte; (3) Core: assert accept/reject per scenario (pq-only, mixed, classical-only, corrupted sig); (4) Add unit test: 3-of-5 PQ multisig with valid/invalid signatures. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R3-PV-09 enriched")
else:
    print("Arena R3-PV-09 NOT found")

# --- Qwen C10: compute_state_hash deferred ---
old = "- [ ] Qwen C10 [Qwen CRITICAL consensus-determinism] — compute_state_hash() bound into PQ witness signatures even though AX-R10 deferred to Fork 2; iterates via non-canonical for_each_index; SHA-256 not SHA-384; compute_state_hash_for_block is stub. Fix: gate state_anchor off for Fork 1 or complete canonical AX-R10 (SHA-384, canonical ordering, two-serializer agreement). <difficulty-8>"
new = """- [ ] Qwen C10 [Qwen CRITICAL consensus-determinism] — compute_state_hash() bound into PQ witness signatures even though AX-R10 deferred to Fork 2; iterates via non-canonical for_each_index; SHA-256 not SHA-384; compute_state_hash_for_block is stub. Fix: gate state_anchor off for Fork 1 or complete canonical AX-R10 (SHA-384, canonical ordering, two-serializer agreement). INVESTIGATION: Core compute_state_hash_for_block() is stub (hashes header + params + chain id). PQ witness signatures bind state_anchor but AX-R10 two-serializer agreement deferred to Fork 2. Non-canonical for_each_index iteration, SHA-256 instead of SHA-384. Fix: (1) Core: gate state_anchor off in Fork 1 (empty/zero); (2) Core: or implement canonical AX-R10 (SHA-384, canonical index ordering, two-serializer agreement); (3) Core: compute_state_hash_for_block returns placeholder, not consensus-critical until Fork 2; (4) Add unit test: state hash stable across serializer implementations. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Qwen C10 enriched")
else:
    print("Qwen C10 NOT found")

# --- GLM F9: wallet read_memo_pq cross-account ---
old = "- [ ] GLM F9 [GLM MEDIUM pqc-wallet-v2] — Wallet read_memo_pq fails open across accounts via global plaintext cache: local_memo_store matched only on KEM-ct hash (ignoring account id half of key); sent plaintext persisted in wallet_data with no zeroization on lock. Fix: match on full (account_id, memo_key) pair; store sent copies in non-persisted in-memory map; zeroize on lock like decapsulation keys. <difficulty-6>"
new = """- [ ] GLM F9 [GLM MEDIUM pqc-wallet-v2] — Wallet read_memo_pq fails open across accounts via global plaintext cache: local_memo_store matched only on KEM-ct hash (ignoring account id half of key); sent plaintext persisted in wallet_data with no zeroization on lock. Fix: match on full (account_id, memo_key) pair; store sent copies in non-persisted in-memory map; zeroize on lock like decapsulation keys. INVESTIGATION: Core wallet local_memo_store keyed by pair<account_id_type, fc::sha256> but read_memo_pq matches only on KEM-ct hash (ignoring account_id). Plaintext copies persisted in wallet_data without zeroization on lock. Fix: (1) Core: match on full (account_id, memo_key) pair; (2) Core: store sent copies in non-persisted in-memory map only; (3) Core: zeroize plaintext on wallet lock; (4) JS/Python: same cross-account isolation in their wallet implementations. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("GLM F9 enriched")
else:
    print("GLM F9 NOT found")

# --- Deepseek CORE-02: mixed authority classical early-return ---
old = "- [ ] Deepseek CORE-02 [Deepseek CRITICAL consensus-determinism] — mixed classical/PQ authority cannot satisfy threshold classically: classical early-return guarded by `!has_pq_keys`; later requires all PQ keys. Fix: allow early success when classical weight alone reaches threshold regardless of has_pq_keys; PQ weight additive. <difficulty-8>"
new = """- [ ] Deepseek CORE-02 [Deepseek CRITICAL consensus-determinism] — mixed classical/PQ authority cannot satisfy threshold classically: classical early-return guarded by `!has_pq_keys`; later requires all PQ keys. Fix: allow early success when classical weight alone reaches threshold regardless of has_pq_keys; PQ weight additive. INVESTIGATION: Core verify_authority checks `!has_pq_keys` before classical early-return — mixed authorities with classical weight reaching threshold still require PQ signatures. PQ weight must be additive, not all-or-nothing. Fix: (1) Core: allow classical early-return when classical weight >= threshold regardless of has_pq_keys; (2) Core: PQ weight additive (sum verified PQ key weights); (3) Add unit test: mixed authority with classical weight reaching threshold passes without PQ sigs; (4) Add unit test: mixed authority needs PQ sigs when classical weight insufficient. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-02 enriched")
else:
    print("Deepseek CORE-02 NOT found")

# --- Deepseek CORE-04: hybrid tag-3 only verifies ML-DSA leg ---
old = "- [ ] Deepseek CORE-04 [Deepseek CRITICAL cross-leg-integration] — hybrid tag-3 verifies only ML-DSA leg; 65-byte classical leg never verified. Fix: verify both legs; recover classical key from compact sig, compare to authority key_auths, require both legs. <difficulty-8>"
new = """- [ ] Deepseek CORE-04 [Deepseek CRITICAL cross-leg-integration] — hybrid tag-3 verifies only ML-DSA leg; 65-byte classical leg never verified. Fix: verify both legs; recover classical key from compact sig, compare to authority key_auths, require both legs. INVESTIGATION: Core hybrid signature verification (tag 3) only verifies ML-DSA-87 leg; classical 65-byte compact signature never verified against authority key_auths. Both legs must be verified. Fix: (1) Core: verify classical leg — recover key from compact sig, compare to authority key_auths; (2) Core: require both ML-DSA and classical signatures valid; (3) Add unit test: hybrid sig with valid ML-DSA but invalid classical sig fails; (4) Add unit test: hybrid sig with valid classical but invalid ML-DSA fails; (5) Add unit test: hybrid sig with both valid passes. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-04 enriched")
else:
    print("Deepseek CORE-04 NOT found")

# --- Deepseek CORE-05: PQ witness block signature not validated ---
old = "- [ ] Deepseek CORE-05 [Deepseek CRITICAL pqc-protocol-variant] — PQ witness block signature not validated: verify_signing_witness() only calls validate_signee (classical); no validate_pq_signee call. Fix: after fork gate, require PQ witness key + call validate_pq_signee; reject absent/malformed/wrong-key/invalid PQ signatures. <difficulty-8>"
new = """- [ ] Deepseek CORE-05 [Deepseek CRITICAL pqc-protocol-variant] — PQ witness block signature not validated: verify_signing_witness() only calls validate_signee (classical); no validate_pq_signee call. Fix: after fork gate, require PQ witness key + call validate_pq_signee; reject absent/malformed/wrong-key/invalid PQ signatures. INVESTIGATION: Core verify_signing_witness() only validates classical signing key. After PQ activation, witnesses with PQ keys must also have their PQ block signature validated. Fix: (1) Core: after fork gate, require validate_pq_signee call; (2) Core: reject absent/malformed/wrong-key/invalid PQ witness signatures; (3) Core: witness plugin must not produce classical-only blocks when PQ key on-chain; (4) Add unit test: PQ witness block with invalid PQ signature rejected; (5) Add unit test: PQ witness block with valid PQ signature accepted. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-05 enriched")
else:
    print("Deepseek CORE-05 NOT found")

# --- Deepseek CORE-06: default block-generation no PQ signature ---
old = "- [ ] Deepseek CORE-06 [Deepseek CRITICAL pqc-protocol-variant] — default block-generation path doesn't attach PQ witness signature (only separate PQ overload does). Fix: unify path; if witness has PQ key and PQ active, always attach PQ signature. <difficulty-8>"
new = """- [ ] Deepseek CORE-06 [Deepseek CRITICAL pqc-protocol-variant] — default block-generation path doesn't attach PQ witness signature (only separate PQ overload does). Fix: unify path; if witness has PQ key and PQ active, always attach PQ signature. INVESTIGATION: Core witness block generation has separate PQ overload that isn't called by default path. After fork activation, blocks from witnesses with PQ keys lack PQ signatures and get rejected. Fix: (1) Core: unify block-generation path; if witness has PQ key and PQ active, always attach PQ signature; (2) Core: remove separate PQ overload or make default call it; (3) Add unit test: block from PQ-enabled witness includes PQ signature; (4) Add unit test: block from classical-only witness has no PQ signature pre-activation. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-06 enriched")
else:
    print("Deepseek CORE-06 NOT found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done enriching batch 3!")