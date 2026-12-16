#!/usr/bin/env python3
"""Enrich batch 4 of open TODO items with implementation context."""

with open('/workspace/TODO.md', 'r', encoding='utf-8') as f:
    content = f.read()

# --- Deepseek CORE-07: account_migrate_pq address_auths owner+active ---
old = "- [ ] Deepseek CORE-07 [Deepseek CRITICAL pqc-key-backup-recovery] — account_migrate_pq cannot migrate address_auths for owner+active correctly (single address_keys compared against both). Fix: separate owner/active address_keys or apply per-authority. <difficulty-8>"
new = """- [ ] Deepseek CORE-07 [Deepseek CRITICAL pqc-key-backup-recovery] — account_migrate_pq cannot migrate address_auths for owner+active correctly (single address_keys compared against both). Fix: separate owner/active address_keys or apply per-authority. INVESTIGATION: Core account_migrate_pq operation has single address_keys list applied to both owner and active authorities. Owner and active may have different address_auths that need separate replacement key sets. Fix: (1) Core: add separate owner_address_keys and active_address_keys fields; (2) Core: apply per-authority replacement sets; (3) Core: validate each current address maps to its authority's replacement keys; (4) JS/Python: update account_migrate_pq builder for separate owner/active keys. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-07 enriched")
else:
    print("Deepseek CORE-07 NOT found")

# --- Deepseek CORE-08: address_keys classical not PQ ---
old = "- [ ] Deepseek CORE-08 [Deepseek Important pqc-key-backup-recovery] — account_migrate_pq address_keys are classical public_key_type, not PQ keys → address-authority account can't become pq-only. Fix: replacement field accepts pq_public_key_type or separate pq_address_keys. <difficulty-7>"
new = """- [ ] Deepseek CORE-08 [Deepseek Important pqc-key-backup-recovery] — account_migrate_pq address_keys are classical public_key_type, not PQ keys → address-authority account can't become pq-only. Fix: replacement field accepts pq_public_key_type or separate pq_address_keys. INVESTIGATION: Core account_migrate_pq address_keys field is classical public_key_type (33-byte secp256k1). Address authorities using PQ keys can't migrate because there's no PQ key type for address_keys. Fix: (1) Core: add pq_address_keys field accepting pq_public_key_type; (2) Core: address_key mapping supports both classical and PQ keys; (3) JS/Python: update account_migrate_pq builder for PQ address keys; (4) Cross-repo wire test. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    print("Deepseek CORE-08 enriched")
else:
    print("Deepseek CORE-08 NOT found")

# --- Deepseek CORE-07 duplicate check ---
# Actually CORE-07 already done above. Let me do R4-PM-06.

# --- Arena R4-PM-06: registry entry not bound to signing account ---
old = "- [ ] Arena R4-PM-06 [Arena CRITICAL memo-registry] — registry entry not bound to signing account; payload account may name any account; required_auths never compared; entry can replace without account_migrate_pq; ML-KEM key decoded with ML-DSA base58. Fix: bind payload account to required_auths; append-only with sequence; verify witness-quorum countersignatures; decode key via ML-KEM codec. <difficulty-8>"
new = """- [ ] Arena R4-PM-06 [Arena CRITICAL memo-registry] — registry entry not bound to signing account; payload account may name any account; required_auths never compared; entry can replace without account_migrate_pq; ML-KEM key decoded with ML-DSA base58. Fix: bind payload account to required_auths; append-only with sequence; verify witness-quorum countersignatures; decode key via ML-KEM codec. INVESTIGATION: Core registry_entry allows payload account to name any account, not bound to signing account. required_auths not compared. Entries can replace without account_migrate_pq. ML-KEM key (1568 bytes) decoded with ML-DSA base58 (wrong codec). Fix: (1) Core: bind payload account to signing account/required_auths; (2) Core: append-only with sequence numbers; (3) Core: verify witness-quorum countersignatures for replacement; (4) Core: require account_migrate_pq for entry replacement; (5) Core: decode ML-KEM keys via ML-KEM codec (BTSKEM base58, tag 0xFF + 1568 bytes); (6) JS/Python: same registry client validation. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-PM-06 enriched")
else:
    print("Arena R4-PM-06 NOT found")

# --- Arena R4-PM-07: confidential ops disable timing ---
old = "- [ ] Arena R4-PM-07 [Arena Important pqc-memo-registry] — confidential ops disabled the moment is_pq_serialization_active() true; unblind exit window measured from compile-time HARDFORK_BTS_PQ_1_TIME (reverse of spec: vote → 12 months → disable); before hardfork time unblind has no lower bound. Fix: record disable height/time in chain state on committee vote; compute exit window from that value; refuse new blind ops after window elapses; refuse unblind before window opens. <difficulty-6>"
new = """- [ ] Arena R4-PM-07 [Arena Important pqc-memo-registry] — confidential ops disabled the moment is_pq_serialization_active() true; unblind exit window measured from compile-time HARDFORK_BTS_PQ_1_TIME (reverse of spec: vote → 12 months → disable); before hardfork time unblind has no lower bound. Fix: record disable height/time in chain state on committee vote; compute exit window from that value; refuse new blind ops after window elapses; refuse unblind before window opens. INVESTIGATION: Core confidential_evaluator.cpp disables blind ops immediately when PQ serialization active. Spec requires: committee vote → 12-month exit window → disable new blind ops → refuse unblind before window opens. Compile-time HARDFORK_BTS_PQ_1_TIME used instead of recorded vote time. Fix: (1) Core: record disable height/time in chain state on committee vote; (2) Core: compute exit window from recorded vote time (+12 months); (3) Core: refuse new blind ops after exit window elapses; (4) Core: refuse unblind before exit window opens; (5) Add unit test: exit window timing. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-PM-07 enriched")
else:
    print("Arena R4-PM-07 NOT found")

# --- Arena R4-W2-04: PQ private keys not persisted ---
old = "- [ ] Arena R4-W2-04 [Arena Important pqc-wallet-v2] — PQ private keys/memo secrets not persisted securely: _pq_keys/_pq_memo_keys in-memory only, cleared by lock() → lost at lock/restart; wallet_data has cleartext pq_private_keys/pq_memo_keys but nothing writes them; local_memo_store not reflected. Fix: put PQ signing/memo keys inside encrypted plain_keys blob; remove cleartext members; reflect local_memo_store inside encrypted blob. <difficulty-6>"
new = """- [ ] Arena R4-W2-04 [Arena Important pqc-wallet-v2] — PQ private keys/memo secrets not persisted securely: _pq_keys/_pq_memo_keys in-memory only, cleared by lock() → lost at lock/restart; wallet_data has cleartext pq_private_keys/pq_memo_keys but nothing writes them; local_memo_store not reflected. Fix: put PQ signing/memo keys inside encrypted plain_keys blob; remove cleartext members; reflect local_memo_store inside encrypted blob. INVESTIGATION: Python wallet.py:88 _pq_keys dict in-memory only, cleared by lock(). wallet_data has pq_private_keys/pq_memo_keys cleartext members (wallet_structs.hpp:395) but nothing writes them. local_memo_store not in FC_REFLECT(wallet_data). Fix: (1) Python: move _pq_keys into encrypted plain_keys blob; (2) Python: persist PQ keys on save, load on startup; (3) Core: move local_memo_store into encrypted blob; reflect it; (4) Remove cleartext pq_private_keys/pq_memo_keys from wallet_data; (5) Zeroize on lock. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-W2-04 enriched")
else:
    print("Arena R4-W2-04 NOT found")

# --- Arena R4-W2-06: wallet no PQ signing path ---
old = "- [ ] Arena R4-W2-06 [Arena Important pqc-wallet-v2] — wallet has no PQ signing path: no method attaches pq_signature_type to a transaction; get_pq_private_key decodes stored key as mldsa87_private_key while import_pq_key stores 'PQ-WIF:'+base58(32-byte seed). Fix: add sign_transaction_pq (compute PQ-leg digest, sign with each required PQ key, append pq_signature_type envelopes); make get_pq_private_key decode PQ-WIF seed same as import_pq_key. <difficulty-7>"
new = """- [ ] Arena R4-W2-06 [Arena Important pqc-wallet-v2] — wallet has no PQ signing path: no method attaches pq_signature_type to a transaction; get_pq_private_key decodes stored key as mldsa87_private_key while import_pq_key stores 'PQ-WIF:'+base58(32-byte seed). Fix: add sign_transaction_pq (compute PQ-leg digest, sign with each required PQ key, append pq_signature_type envelopes); make get_pq_private_key decode PQ-WIF seed same as import_pq_key. INVESTIGATION: Python wallet.py has get_pq_private_key() that decodes stored key as mldsa87_private_key, but import_pq_key() stores 'PQ-WIF:'+base58(32-byte seed). No sign_transaction_pq method exists. Fix: (1) Python: add sign_transaction_pq() computing PQ-leg digest, signing with each required PQ key, appending pq_signature_type envelopes; (2) Python: make get_pq_private_key() decode PQ-WIF seed same as import_pq_key(); (3) JS: add sign_transaction_pq to WalletV2; (4) Core: add PQ signing path to wallet; (5) Cross-repo test: PQ-signed transaction verifies. <difficulty-7>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R4-W2-06 enriched")
else:
    print("Arena R4-W2-06 NOT found")

# --- Arena R7-PR-01: Gate G1(a)/G1(8) replay ---
old = "- [ ] Arena R7-PR-01 [Arena Critical production-readiness] — Gate G1(a)/G1(8) unmet: no recorded mainnet block log, no replay artefact; replay-scope.md is a 1,101-block synthetic log (not mainnet, predates branch tip, FC_PQ_REQUIRE_DUAL_VERIFIER off); no nightly assurance workflow. Fix: record real mainnet block log; replay on repaired branch with dual verifier on; publish head id + coverage; nightly workflow 7 consecutive green days. <difficulty-8>"
new = """- [ ] Arena R7-PR-01 [Arena Critical production-readiness] — Gate G1(a)/G1(8) unmet: no recorded mainnet block log, no replay artefact; replay-scope.md is a 1,101-block synthetic log (not mainnet, predates branch tip, FC_PQ_REQUIRE_DUAL_VERIFIER off); no nightly assurance workflow. Fix: record real mainnet block log; replay on repaired branch with dual verifier on; publish head id + coverage; nightly workflow 7 consecutive green days. INVESTIGATION: replay-scope.md is synthetic 1,101-block log, not mainnet, predates branch tip, FC_PQ_REQUIRE_DUAL_VERIFIER off. No nightly assurance workflow exists. Fix: (1) Core: record real mainnet block log from repaired branch; (2) Core: replay with FC_PQ_REQUIRE_DUAL_VERIFIER on; (3) Core: publish head id + coverage metrics; (4) Core: nightly assurance workflow with 7 consecutive green days; (5) Record evidence in build/evidence/replay/. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R7-PR-01 enriched")
else:
    print("Arena R7-PR-01 NOT found")

# --- Arena R7-PR-04: Gate G1(c)-(f) evidence ---
old = "- [ ] Arena R7-PR-04 [Arena Critical production-readiness] — Gate G1(c)-(f) no evidence: no witness-commitment record, no explorer integration, no exchange-conformance artefact, no rollback rehearsal (rollback-rehearsal.log is a written procedure with no command output). Fix: execute+log each condition on testnet; attach artefacts to release. <difficulty-8>"
new = """- [ ] Arena R7-PR-04 [Arena Critical production-readiness] — Gate G1(c)-(f) no evidence: no witness-commitment record, no explorer integration, no exchange-conformance artefact, no rollback rehearsal (rollback-rehearsal.log is a written procedure with no command output). Fix: execute+log each condition on testnet; attach artefacts to release. INVESTIGATION: No witness-commitment record (80% of witnesses committed to PQ upgrade). No explorer integration rendering PQ transactions. No exchange-conformance artefact. rollback-rehearsal.log is procedure only, no command output. Fix: (1) Execute witness commitment vote on testnet; record signatures; (2) Integrate with 2 explorers to render PQ transactions; (3) Run exchange conformance tests against testnet; (4) Execute rollback rehearsal; record command output; (5) Attach all artefacts to release. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("Arena R7-PR-04 enriched")
else:
    print("Arena R7-PR-04 NOT found")

# --- Arena PO-03: formal verification model ---
old = "- [ ] Arena PO-03 [Important formal-verification] — formal model (model.py/PQAuthority.tla/configs) encodes same misclassification as core classify_authority (PQ-alone-reaches-threshold + classical present → 'mixed', not pq_only); all three disagree with A3 §4.12. Cross-check couldn't execute (no TLC/Java). Fix: add pq_only branch (PqTotal>=Threshold) to both models; change config to expect 'pq_only'; mirror change to core + JS/Python classifiers; re-run run.sh. <difficulty-6>"
new = """- [ ] Arena PO-03 [Important formal-verification] — formal model (model.py/PQAuthority.tla/configs) encodes same misclassification as core classify_authority (PQ-alone-reaches-threshold + classical present → 'mixed', not pq_only); all three disagree with A3 §4.12. Cross-check couldn't execute (no TLC/Java). Fix: add pq_only branch (PqTotal>=Threshold) to both models; change config to expect 'pq_only'; mirror change to core + JS/Python classifiers; re-run run.sh. INVESTIGATION: A3 §4.12 defines four-class authority classification: pq_only = PqTotal >= Threshold regardless of classical presence. Core classify_authority, JS pq-status.js, Python compute_protection_status, and formal models all misclassify as 'mixed' when classical keys present. Fix: (1) Formal model: add pq_only branch (PqTotal >= Threshold); (2) Formal config: expect 'pq_only' for PqTotal >= Threshold cases; (3) Core: fix classify_authority() four-class logic; (4) JS: fix pq-status.js four-class classification; (5) Python: fix compute_protection_status four-class classification; (6) Re-run run.sh; install TLC/Java if needed. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena PO-03 enriched")
else:
    print("Arena PO-03 NOT found")

# --- Arena PO-04: attack tree missing attacks ---
old = "- [ ] Arena PO-04 [Important attack-tree-redteam] — attack tree prices 9 attacks but omits: classical key theft during transition, hybrid downgrade, agility abuse (disable last PQ family), governance capture, supply-chain compromise, single-seed compromise; 4 of 9 prices qualitative (not USD); cited mitigations weaker than stated (floor accepts disabling ML-DSA-87; pq_required isolates node; sunset guard immediate). Fix: add 6 missing attacks with USD/time/access; convert qualitative prices; re-verify mitigations against code after fixes; mark 'partial' until test passes. <difficulty-6>"
new = """- [ ] Arena PO-04 [Important attack-tree-redteam] — attack tree prices 9 attacks but omits: classical key theft during transition, hybrid downgrade, agility abuse (disable last PQ family), governance capture, supply-chain compromise, single-seed compromise; 4 of 9 prices qualitative (not USD); cited mitigations weaker than stated (floor accepts disabling ML-DSA-87; pq_required isolates node; sunset guard immediate). Fix: add 6 missing attacks with USD/time/access; convert qualitative prices; re-verify mitigations against code after fixes; mark 'partial' until test passes. INVESTIGATION: docs/attack-tree.md has 9 attacks but omits 6 critical ones. 4 prices qualitative. Mitigations in tree are weaker than code actually implements. Fix: (1) Add 6 missing attacks with USD/time/access estimates; (2) Convert 4 qualitative prices to USD; (3) Re-verify mitigations against current code; (4) Mark mitigations 'partial' until corresponding test passes; (5) Re-map attack-tree.md to security-target.md one-to-one. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena PO-04 enriched")
else:
    print("Arena PO-04 NOT found")

# --- Arena PO-05: Security Target 7 non-guarantees ---
old = "- [ ] Arena PO-05 [Important deliverable-alignment] — Security Target lists 7 non-guarantees that don't match A3 §4.15's required 7 (missing: stolen active key spending liquid funds; single broken hash family; governance within floor; pure-JS signing not constant-time; HSM/hardware-wallet gap; hybrid key independence). Fix: rewrite security-target.md around the 7 A3 limits; re-map attack-tree.md one-to-one. <difficulty-6>"
new = """- [ ] Arena PO-05 [Important deliverable-alignment] — Security Target lists 7 non-guarantees that don't match A3 §4.15's required 7 (missing: stolen active key spending liquid funds; single broken hash family; governance within floor; pure-JS signing not constant-time; HSM/hardware-wallet gap; hybrid key independence). Fix: rewrite security-target.md around the 7 A3 limits; re-map attack-tree.md one-to-one. INVESTIGATION: docs/security-target.md has 7 non-guarantees but they don't match A3 §4.15's required list. Missing: (1) stolen active key spending liquid funds; (2) single broken hash family; (3) governance within floor; (4) pure-JS signing not constant-time; (5) HSM/hardware-wallet gap; (6) hybrid key independence. Fix: (1) Rewrite security-target.md around 7 A3 §4.15 limits; (2) Re-map attack-tree.md one-to-one to security targets; (3) Verify each non-guarantee is technically accurate. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("Arena PO-05 enriched")
else:
    print("Arena PO-05 NOT found")

# --- R0-CM-01: fc submodule gitlink ---
old = "- [ ] R0-CM-01 [Arena CRITICAL compile-matrix-gate] — libraries/fc submodule gitlink pins 05ae2ec7a0114dae30da050a01d84c33d89142cb which does NOT exist upstream (verified: `git ls-remote origin` returns no match; neither 05ae2ec7 nor 087eb51a appear in remote refs). Entire fc PQ layer unreviewable/unbuildable via clean clone. AGENTS.md claims WP-C1 COMPLETE (unsupported). Fix: publish fc work on a public ref and move the .gitmodules gitlink; until then remove green core claims from AGENTS.md/TODO.md/whitepaper. Acceptance: clean `git clone --recurse-submodules`; `tooling/check_submodule_pins.py --check` exits 0. <difficulty-6>"
new = """- [ ] R0-CM-01 [Arena CRITICAL compile-matrix-gate] — libraries/fc submodule gitlink pins 05ae2ec7a0114dae30da050a01d84c33d89142cb which does NOT exist upstream (verified: `git ls-remote origin` returns no match; neither 05ae2ec7 nor 087eb51a appear in remote refs). Entire fc PQ layer unreviewable/unbuildable via clean clone. AGENTS.md claims WP-C1 COMPLETE (unsupported). Fix: publish fc work on a public ref and move the .gitmodules gitlink; until then remove green core claims from AGENTS.md/TODO.md/whitepaper. Acceptance: clean `git clone --recurse-submodules`; `tooling/check_submodule_pins.py --check` exits 0. INVESTIGATION: .gitmodules in repos/bitshares-core points to fc submodule commit 05ae2ec7 (or 087eb51a per AGENTS.md context) which doesn't exist on any remote. Clean clone fails at submodule fetch. Fix: (1) Publish fc PQ work on a public git ref; (2) Move .gitmodules gitlink to published commit; (3) Remove green WP-C1 COMPLETE claims from AGENTS.md/TODO.md/whitepaper until submodule is public; (4) Verify clean `git clone --recurse-submodules` succeeds; (5) Verify `tooling/check_submodule_pins.py --check` exits 0. <difficulty-6>"""

if old in content:
    content = content.replace(old, new)
    print("R0-CM-01 enriched")
else:
    print("R0-CM-01 NOT found")

# --- R2-HF-01: serialization_format_for_block moving boundary ---
old = "- [ ] R2-HF-01 [Arena CRITICAL hardfork-upgrade-safety] — serialization_format_for_block with activation==0 classifies by `block_num > head_block_num()` (moving boundary); time-floor path marks blocks current but they later classify as legacy → fetch/unpack from wrong offset → serving/fork-switch/restart break after hardfork time. Fix: record first current-format height in chain state (global_property) on every activation path; selector uses only recorded height. <difficulty-8>"
new = """- [ ] R2-HF-01 [Arena CRITICAL hardfork-upgrade-safety] — serialization_format_for_block with activation==0 classifies by `block_num > head_block_num()` (moving boundary); time-floor path marks blocks current but they later classify as legacy → fetch/unpack from wrong offset → serving/fork-switch/restart break after hardfork time. Fix: record first current-format height in chain state (global_property) on every activation path; selector uses only recorded height. INVESTIGATION: Core db_block.cpp:92-113 serialization_format_for_block() uses `block_num > head_block_num()` which is a moving boundary — blocks classified as current at one head height may later classify as legacy as head advances. Time-floor path also problematic. Fix: (1) Core: record first current-format height in global_property on activation; (2) Core: serialization_format_for_block() uses only recorded immutable height; (3) Core: remove moving-boundary logic; (4) Add unit test: block classification stable across head advances; (5) Add unit test: activation height recorded once, never changes. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-HF-01 enriched")
else:
    print("R2-HF-01 NOT found")

# --- R2-HF-02: pq_activation_block_num committee-settable ---
old = "- [ ] R2-HF-02 [Arena CRITICAL hardfork-upgrade-safety] — pq_activation_block_num is committee-settable; proposal may set any value → past height reclassifies historical blocks; future height while active produces legacy block that validate_block_header rejects (chain halt). Fix: reject proposals setting pq_activation_block_num; chain alone stamps it in do_apply. <difficulty-8>"
new = """- [ ] R2-HF-02 [Arena CRITICAL hardfork-upgrade-safety] — pq_activation_block_num is committee-settable; proposal may set any value → past height reclassifies historical blocks; future height while active produces legacy block that validate_block_header rejects (chain halt). Fix: reject proposals setting pq_activation_block_num; chain alone stamps it in do_apply. INVESTIGATION: Core chain_parameters allows committee to set pq_activation_block_num via proposal. A proposal could set it to a past height (reclassifying historical blocks) or future height (producing legacy blocks post-activation that get rejected → chain halt). Fix: (1) Core: reject proposals setting pq_activation_block_num; (2) Core: chain alone stamps activation block num in do_apply; (3) Add unit test: proposal setting pq_activation_block_num rejected; (4) Add unit test: chain-stamped activation height immutable. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-HF-02 enriched")
else:
    print("R2-HF-02 NOT found")

# --- R2-HF-03: compute_state_hash O(state) per block ---
old = "- [ ] R2-HF-03 [Arena CRITICAL hardfork-upgrade-safety] — compute_state_hash() iterates every index/packs every object per block in the production path (O(state size) per block, 3s interval) → witnesses fall behind → chain stalls. Spec: anchor emitted once, first PQ-signed block at activation+10min. Fix: emit anchor once, empty elsewhere. <difficulty-8>"
new = """- [ ] R2-HF-03 [Arena CRITICAL hardfork-upgrade-safety] — compute_state_hash() iterates every index/packs every object per block in the production path (O(state size) per block, 3s interval) → witnesses fall behind → chain stalls. Spec: anchor emitted once, first PQ-signed block at activation+10min. Fix: emit anchor once, empty elsewhere. INVESTIGATION: Core compute_state_hash() iterates all indexes/packs all objects every block — O(state size) per 3-second block. Witnesses can't keep up → chain stalls. Fix: (1) Core: emit state anchor only once (first PQ-signed block at activation+10min); (2) Core: empty/zero state_anchor in all other blocks; (3) Core: remove per-block full-state iteration from production path; (4) Add unit test: state hash emitted once; (5) Add unit test: block production time within budget. <difficulty-8>"""

if old in content:
    content = content.replace(old, new)
    print("R2-HF-03 enriched")
else:
    print("R2-HF-03 NOT found")

with open('/workspace/TODO.md', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done enriching batch 4!")