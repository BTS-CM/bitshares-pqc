

[12/7/26 1:03 AM] Þóm: I have a new PQ approach in my repos:

• bitshares-core: https://github.com/pi314x/bitshares-core/tree/post-quantum-migration-plan
• bitshares-fc: https://github.com/pi314x/bitshares-fc/tree/post-quantum-migration-plan


# Analyis of github.com/pi314x vs BitShares_PQC_Build_Specification.md via Qwen4-Max at https://chat.qwen.ai follows: 


# Part I. Final Comparative Review

## Maturity is asymmetric, not ranked

The two artifacts are not competing versions of the same thing. BTS-PQ-1 is a **program specification**: governance, economics, client-library revival, exchange readiness, TLS posture, CBOM, and a branch topology an agent can execute. The repository is a **partially built cryptographic core with an adversarial design record**: `fc::pq` code, vendored pinned backends, a second verifier, fault tests, ACVP vector extraction, a TLA+ model cross-checked against a Python model checker, six logged adversarial reviews, and seven BSIP drafts. Its own status line says draft, needs review by two humans, not used by any consensus code yet.

So the correct verdict is not "which plan wins." It is: **BTS-PQ-1 is the right vehicle, and the repository contains roughly a dozen hardening primitives that BTS-PQ-1 is missing, several of which are consensus-safety critical rather than optional.**

## Where BTS-PQ-1 is clearly correct and the repository is wrong or impractical

| Question | BTS-PQ-1 | Repository | Verdict |
|---|---|---|---|
| Default signature suite | ML-DSA-87, CNSA 2.0 aligned | Dual-family ML-DSA **and** SLH-DSA required at HF-PQ2 | Spec. Mandatory 7.8 kB to 29.8 kB hash-based signatures on every value-bearing authority is not survivable at 2 MB blocks. |
| Institutional scoring | Explicit CNSA 2.0 / IR 8547 / PP-26-4956 mapping, readiness gates | Cites IR 8547 **initial public draft**, no exchange or custodian track | Spec. |
| Key continuity | Brainkey-compatible HKDF derivation, no new backup | New seed profiles, recovery commitments, vaults | Spec. This is the single largest adoption-risk reducer in either document. |
| Client ecosystem | JS and Python revival with named maintenance owners, conformance suite, audit gates | C++ only | Spec. |
| Confidential operations | Deprecation with its own BSIP, 12-month exit window, stakeholder plan | Pedersen listed as vulnerable, no governance plan | Spec. |
| Release signing | LMS SP 800-208, HSM one-time counter, dual-signed with ML-DSA-87 | SP 800-208 excluded outright | Spec. The repository's state-reuse objection applies to account keys and backup-restorable signers, not to HSM-counter release signing. |
| Cost tiers | ML-DSA-65 and hash-committed authorities as opt-in economics | Light profile plus mandatory dual-family | Spec, with a repository-derived profile concept added below. |

## Where the repository is clearly correct and BTS-PQ-1 has a real gap

These are the adoptions. Ordered by severity.

1. **Canonical state hash and history anchor.** BTS-PQ-1 says "PQ-signed checkpoints/snapshots MUST be published" and never defines what bytes are hashed. The repository's PQ-C-1 defines the object spaces, the exclusions (`operation_history`, `transaction_history`, `account_history`), and the snapshot point, precisely because undefined state hashing splits the network at the anchor block. This is a consensus-safety hole in the current spec, not a nice-to-have.
2. **Constant-time legacy ECDH.** The repository found and fixed a measured timing leak: `fc::ecc::private_key::get_shared_secret` used variable-time `secp256k1_ecmult`. BTS-PQ-1's inventory does not mention it. This is a live, present-day defect on memos, P2P and wallets, fixable **without a fork**.
3. **Two independent verifiers plus disagreement telemetry.** BTS-PQ-1 selects one backend per build via `FC_PQ_IMPL`. Against an agentic build system with repository write access, single-implementation verification is the wrong trust model. The repository's `verifier_disagreement_count()` with a mandatory operator alert is cheap insurance and directly answers the AI-backdoor threat the spec itself raises.
4. **Canonical encoding uniqueness.** The repository found that `fc::unsigned_int` accepts overlong varints, and responded with exact size checks before allocation, canonical varints for PQ types, and unique-and-ascending hybrid components. BTS-PQ-1 has golden round-trip fixtures but no uniqueness rule. Round-trip tests do not catch malleability.
5. **Explicit no-downgrade rule.** "A sender must use exactly the recipient key's components." BTS-PQ-1 binds context into HKDF info, which prevents UKS but does not by itself forbid component stripping.
6. **Governance-capture invariants.** The repository states that a captured governance majority cannot disable the hash-based family or bypass account delays. BTS-PQ-1 makes algorithm choice a chain parameter owned by the BSIP process, which is exactly the attack surface. Agility needs a constitutional floor.
7. **Formal models cross-checked by two implementations.** Python explicit-state BFS and TLA+/TLC required to agree on distinct-state count, CI on every push, tools pinned by SHA-256. BTS-PQ-1's BSIP-144 freeze/recovery policy is self-described as the most contentious element in the program and has no model.
8. **ECDSA canary tripwire.** Published-seed try-and-increment canary with an emergency sunset path. A detection mechanism, not just a calendar.
9. **Hash-family separation.** SLH-DSA and key commitments must not rest on the same hash family; recovery commitments hash with both. Subtle, cheap, and absent from the spec.
10. **Supply-chain discipline.** Unmodified pinned submodules, all symbols namespaced, vendor randomized APIs disabled so all randomness flows through one audited path, statically linked pinned OpenSSL, CMake hard-fail, reproducible builds.
11. **Human review gate and adversarial review log.** `AGENTS.md` two-human rule plus `POST_QUANTUM_REVIEWS.md`. For a program explicitly written to be executed by an autonomous agent, this belongs in the acceptance gates, not in a README.
12. **Honest security-target statement.** The repository explicitly retracts its own revision 2 over-promise and states that liquid funds are only protected inside a vault. BTS-PQ-1 has no equivalent "what this does not protect" section.
13. **Minimal-first-hardfork principle.** Where hardening and the ECDSA exit compete for time, the exit wins. BTS-PQ-1 loads a great deal into one coordination event.

## Discrepancies that must be reconciled before any BSIP is filed

- **IR 8547 status.** Spec says final, Oct 27, 2026. Repository says initial public draft, Nov 2024. Both cannot be cited as authoritative in one package.
- **Lattice-paper attribution.** Spec credits Cloudflare and PQShield analyses; repository credits "the CIRG."
- **KDF and hash selection.** Spec: HKDF-SHA-384, SHA-384/512. Repository: HKDF-SHA-512, SHA-2/SHA-3 split, `sha3_256`.
- **Argon2id floor.** Spec: 64 MiB, t=3, p=1. Repository: 256 MiB, t=3, 80-bit entropy floor.
- **New-era identifiers.** Spec: SHA-384 or truncated, fork-gated option. Repository: SHA-256 in v2 formats.
- **Public key location.** Spec S-2 resolves keys from authority. Repository carries the key in the signature because authorities hold 33-byte commitments. These are incompatible unless S-2 is amended for the commitment mode.

Everything below adopts the repository's **design primitives** while preserving BTS-PQ-1's algorithm selection, economics, UX and governance model. No new mandatory cryptography is imposed on ordinary accounts.

---

# Part II. Formal Build Specification

```
BUILD SPECIFICATION AMENDMENT · BTS-PQ-1-A1
BitShares Post-Quantum Migration
Repository Hardening Adoption

Revision 1.0 · December 2026
Amends: BTS-PQ-1 Revision 1.0
Source of adoptions: pi314x/bitshares-core and pi314x/bitshares-fc,
branch post-quantum-migration-plan
Status: Draft for review. Adds no new mandatory algorithm to any tier.
```

## A1. Mandate, scope and precedence

This amendment imports thirteen hardening primitives from the reference repository into the BTS-PQ-1 program. It is executed by the same agentic build system under the same reading rules: RFC 2119 keywords are binding, one work package per feature branch, one logical change per commit, no branch mixes repositories, no branch merges with a failing acceptance test.

**Precedence.** Where this amendment and BTS-PQ-1 conflict, this amendment wins for the sections it explicitly amends (Appendix A-Delta). Where this amendment and an external standard conflict, the standard wins and a deviation note is filed in the branch README. Where this amendment and the reference repository conflict, **BTS-PQ-1 algorithm selection and governance model win**; the repository is a source of mechanisms, not of policy.

**Non-negotiable constraint carried from the repository.** No hardening work in this amendment may delay the exit from secp256k1. If a hardening branch and the consensus signature path compete for the same reviewer or the same fork window, the signature path wins and the hardening branch slips to a later fork. This is a binding scheduling rule, not advice.

**Explicitly not adopted.** See Appendix A-Reject.

## A2. Work package index

| WP | Branch | Repo | Label | Amends |
|---|---|---|---|---|
| A0 | `core/pqa0-ct-ecdh` | core/fc | P0-Blocking, pre-fork | 2.2, 7.2 |
| A1 | `core/pqa1-canonical-parse` | core/fc | P0-Blocking | 3.2, WP-C1 |
| A2 | `core/pqa2-dual-verifier` | core/fc | P0-Blocking | 8.3, WP-C1 |
| A3 | `core/pqa3-assurance` | core | P0-Parallel | 8.2, 9.1 |
| A4 | `core/pqa4-state-anchor` | core | P0-Blocking | 3.2 S-3, WP-C3 |
| A5 | `core/pqa5-canary` | core | P0-Parallel | 10.2, 11 |
| A6 | `core/pqa6-hash-families` | core/fc | P0-Blocking | 3.1, 3.2 S-4 |
| A7 | `core/pqa7-gov-invariants` | core | P0-Blocking | 11.1 |
| A8 | `core/pqa8-protected-profile` | core | P1, opt-in, own fork | 10.2 |
| A9 | `x/pqa9-formal-models` | core | P0-Parallel, gate | 10.2, 11 |
| A10 | `core/pqa10-fork-ladder` | core | P0-Blocking | 9.1, 10.1 |
| A11 | `core/pqa11-kdf-floors` | core/fc | P0-Parallel | 7.2 |
| A12 | `x/pqa12-citation-audit` | all | P0-Parallel | 2.1, App E |
| A13 | `core/pqa13-commitment-reveal` | core | P1 | 3.2 S-2, 4.3 |
| A14 | `x/pqa14-security-target` | all | P0-Parallel | 1, 11 |

Client mirrors: **WP-J6** `js/pqa6-hardening`, **WP-P5** `py/pqa5-hardening`.

---

## A3. Pre-fork hardening (no consensus change)

### WP-A0 `core/pqa0-ct-ecdh` [P0-Blocking, ships before any fork]

The legacy ECDH timing leak is a present-day defect and MUST NOT wait for BTS-PQ-1.

Commits:
1. Add `fc::pq::ecdh_shared_secret`: constant-time secp256k1 scalar multiplication via the OpenSSL Montgomery ladder, output `SHA-512(x)` to preserve the historical return value byte-for-byte.
2. Route `fc::ecc::private_key::get_shared_secret` through it. Affected consumers: legacy memos, P2P sockets, `cli_wallet`, wallet files.
3. Quarantine the former routine as `detail::ecdh_shared_secret_vartime_reference`. It MUST NOT be reachable from any production path.
4. Compatibility test: 500 random key pairs plus a fixed known-answer vector, old versus new, byte-identical.
5. Timing test with the variable-time reference as the **positive control**. The test MUST fail if it cannot distinguish the two, otherwise it is not measuring anything.
6. Release note and advisory: historical memo confidentiality was already at risk from SNDL; this fix addresses a separate classical side channel.

**AX-A0:** compatibility test green; timing test distinguishes new from reference and passes on the new path; full suite green; shipped as a point release on the legacy line, independent of the PQ train.

### WP-A1 `core/pqa1-canonical-parse` [P0-Blocking]

Every PQ wire value MUST have exactly one encoding. Round-trip fixtures are insufficient.

Commits:
1. Exact size checks **before** allocation in `fc::raw` unpack and variant unpack for all PQ types. No allocation driven by an unvalidated length.
2. Canonical varint parsing for PQ types. Overlong encodings rejected. `fc::unsigned_int` is left unchanged for historical data and MUST NOT be used to parse PQ lengths or counts.
3. Hybrid component sets: unique, strictly ascending by stable component id, non-empty, exact match to the recipient key's declared component set. A sender MUST NOT add, remove or reorder components.
4. Negative-vector corpus: overlong varints, duplicate components, descending components, truncated payloads, length fields exceeding the remaining buffer, declared counts exceeding the scheme maximum.
5. Fuzz harness targeting the PQ unpack path only, with the corpus seeded from item 4.

**AX-A1:** every negative vector rejected with a distinct error; 1M fuzz iterations clean under ASan/UBSan; for every accepted encoding, re-serialization is byte-identical to the input.

### WP-A2 `core/pqa2-dual-verifier` [P0-Blocking]

Consensus verification MUST NOT depend on a single implementation.

Commits:
1. Vendor primary implementations as **unmodified pinned git submodules**: `vendor/mldsa-native` v2.1.0, `vendor/mlkem-native` v2.1.0, `vendor/slhdsa-c` at a recorded commit. Record exact versions and hashes in the CBOM.
2. Build them as one static library `fc_pq_vendor`: portable C only, every exported symbol namespaced `fc_pq_*`, **vendor randomized APIs compiled out** so all randomness enters through the audited `fc` DRBG path.
3. Second independent verifier: OpenSSL, pinned release, **statically linked**, built by `scripts/build-openssl-pq.sh`. CMake MUST hard-fail if the pinned version is not found rather than silently falling back.
4. Independence matrix committed to the CBOM: for FIPS-aligned builds the primary MAY be AWS-LC, but the two verifiers MUST be genuinely distinct codebases and the pairing MUST be documented. Two builds of the same codebase do not satisfy this requirement.
5. `fc::pq::public_key::verify` and `fc::pq::kem` decapsulation cross-check paths run both implementations and compare.
6. `fc::pq::verifier_disagreement_count()` exported. On any non-zero value the node MUST log at error level, expose the counter over the database API, and surface it in node health output. Operator documentation MUST state that any non-zero value is an incident.
7. `tests/crypto/pq_fault_tests.cpp`: injected faults in one verifier MUST be detected as a disagreement, not silently accepted.
8. Benchmark harness and published reference-hardware profile.

**Performance gate, binding.** Dual verification is mandatory for block signatures, witness signatures and every value-bearing authority verification. It MUST NOT be sampled or probabilistically skipped on consensus paths. If measured cost exceeds budget, the response is to lower the per-block signature-byte budget (BSIP-142) or raise published witness hardware guidance, **never** to remove the second verifier.

**AX-A2:** all ACVP KATs pass on both verifiers; fault tests detect every injected fault; disagreement counter reachable and alerting; block validation p99 within the budget recorded in the branch README at the governance-set block size on reference hardware; mainnet-snapshot replay within 2x legacy baseline.

### WP-A3 `core/pqa3-assurance` [P0-Parallel]

Commits:
1. `AGENTS.md` at repo root: **no cryptographic or consensus commit authored by an agent may merge without review by two named humans.** Reviewers recorded in the commit trailer. This gate is not waivable by schedule pressure.
2. `POST_QUANTUM_REVIEWS.md`: append-only adversarial review log. Each review records the claim challenged, the finding, and the resulting change or explicit rejection. Over-promises are retracted in writing, not silently edited.
3. `.github/workflows/pq-nightly.yml` and `pq-assurance.yml`: nightly KATs, sanitizers, fuzzing, dudect constant-time spot checks, fault tests, dual-verifier agreement, replay.
4. `tests/crypto/pq_vectors/extract_acvp.py` plus pinned vector corpus with recorded provenance and hashes.
5. Dependency pinning policy and reproducible-build verification across two environments.
6. Zeroization: expanded PQ key material wiped after use; test asserts the wipe is not optimized away.

**AX-A3:** two-human gate enforced by branch protection; nightly green for 7 consecutive days before any ship gate; reproducible build matches; zeroization test passes.

### WP-A11 `core/pqa11-kdf-floors` [P0-Parallel]

Commits:
1. Tiered Argon2id floors. Browser and low-value tier: minimum 64 MiB, t=3, p=1 (unchanged from BTS-PQ-1). **High-value and protected-profile tier: minimum 256 MiB, t=3.**
2. Password entropy floor of 80 bits for the high-value tier, enforced at wallet creation with a clear error, replacing the 12-character minimum.
3. Domain-separated salt including the account identifier, for example `"BTS-PQ-LIGHT/v1/" || account`, so the same password never yields the same seed across accounts.
4. Cross-repo golden vectors for every tier.

**AX-A11:** floors enforced in core, JS and Python; identical derived seeds from identical inputs across all three; weak-password rejection tested.

### WP-A12 `x/pqa12-citation-audit` [P0-Parallel]

Commits:
1. Reconcile every external citation against a dated primary source: IR 8547 status and date, CNSA 2.0 FAQ version, the December 2026 NSA advisory identifier, the RFC number for hybrid TLS groups, the lattice-paper attribution, CMVP module statuses.
2. Publish `references.json` with source, date retrieved, and status. Every number and date in the BSIP package MUST trace to it.
3. File deviation notes for any claim that cannot be substantiated, and remove the claim rather than hedging it.

**AX-A12:** no BSIP cites an unreconciled source; the IR 8547 draft-versus-final conflict is resolved in writing.

### WP-A14 `x/pqa14-security-target` [P0-Parallel]

Commits:
1. Publish a precise security-target section stating what the design does **not** protect. Required admissions: historical memos are eventually public; a stolen active key can spend liquid funds unless they are held under a protected profile; a single broken hash family is only survivable where family separation was actually applied; governance can still change fees and limits.
2. Adopt the retraction discipline: when a security claim is narrowed, the prior claim is quoted and marked superseded.

**AX-A14:** security-target text published in core, JS, Python docs and release notes; reviewed by the same two humans as A3.

---

## A4. Consensus-path adoptions

### WP-A4 `core/pqa4-state-anchor` [P0-Blocking, amends S-3 and WP-C3]

A PQ-signed snapshot without a canonical state definition is a network-split generator.

Commits:
1. New companion specification, normative, defining `state_hash`: the exact object set in protocol space `1.x.x` and implementation space `2.x.x` at a defined snapshot point, with an explicit exclusion table. Minimum exclusions: `1.11.x operation_history`, `2.7.x transaction_history`, `2.9.x account_history`, and every object whose presence depends on node-local configuration. Each exclusion carries a reason.
2. Define the snapshot point unambiguously relative to block boundaries and pending operations.
3. Compute `v1_history_root` over pre-fork blocks.
4. Emit both values in the first post-quantum-signed block at least **10 minutes after** fork activation, signed by the witness PQ keys.
5. Hard-coded checkpoints shipped in the release, updated by governance, covering the pre-fork chain.
6. Node validation: a state obtained from a snapshot or an untrusted replay MUST be checkable against `state_hash` without full replay.
7. Two independent serializers compute `state_hash` in CI and MUST agree byte-for-byte.
8. API: expose anchor height, `v1_history_root`, `state_hash`, local computed hash, and match status.

**AX-A4:** two independent implementations agree on `state_hash` for a mainnet snapshot; a deliberately corrupted state is rejected; a node syncing from snapshot plus anchor reaches the same head as a full-replay node; replay time bounded and published.

### WP-A5 `core/pqa5-canary` [P0-Parallel, fork-gated enforcement]

Commits:
1. `fc::pq::ecdsa_canary_public_key`: secp256k1 point by try-and-increment from a published seed, `SHA-256("BTS-PQ-CANARY/secp256k1/" || seed || "/" || counter)`, first x on the curve, even y. Construction and seed published with test vectors so anyone can reproduce it.
2. Chain object holding the canary address and a claim flag.
3. Detection: any transaction or claim demonstrating control of the canary key sets the flag and emits an emergency event.
4. Emergency path: the flag MAY advance the sunset guard ahead of the ordinary governance timeline. The path MUST be rehearsed and MUST NOT require a fresh multi-week vote to take effect.
5. Documentation states plainly what the canary does and does not prove: a claim is evidence of a break or a leak, not a proof of which.

**AX-A5:** canary reproduced independently in JS and Python from the published seed; testnet claim triggers the emergency path; sunset-guard drill executes end to end.

### WP-A6 `core/pqa6-hash-families` [P0-Blocking, amends 3.1 and S-4]

Commits:
1. Decision record fixing one primary KDF for the program. HKDF-SHA-384 remains primary for CNSA alignment. Where the reference repository uses HKDF-SHA-512, the deviation is recorded and the combiner context strings are re-specified once, normatively, in BSIP-139.
2. **Family separation rule:** key commitments and the hash-based signature family MUST NOT rest on the same hash family. If SLH-DSA-SHA2 parameters are enabled, key commitments use the SHA-3 family, and vice versa. The pairing is recorded in the CBOM.
3. Recovery commitments hash with **both** families, concatenated and domain-separated, so one hash break does not forge a recovery.
4. New-era identifier floor: any identifier used for value-bearing references in the PQ era MUST be at least 256 bits. RIPEMD-160 remains for legacy compatibility only and MUST NOT be the sole reference for PQ-era transactions or TaPoS.
5. Audit and remove `fc::sha1`, `sha224` and `ripemd160` from every consensus-facing path.

**AX-A6:** family-separation invariant asserted in code and tested; recovery commitment vectors cover both families; no consensus path reachable with SHA-1.

### WP-A7 `core/pqa7-gov-invariants` [P0-Blocking, amends 11.1]

Crypto-agility without a floor is a governance attack surface. The following are **consensus-enforced invariants that chain parameters and BSIP votes cannot lower**.

Commits:
1. `disabled_pq_schemes` parameter added for agility, with a hard constraint: it MUST NOT disable the last remaining approved PQ family for value-bearing authorities. A parameter change that would do so is rejected at evaluation, not merely discouraged.
2. After sunset T, no parameter change or vote may re-enable an authority satisfiable by ECDSA alone.
3. For accounts under a protected profile, no parameter change may bypass the owner-change delay or the recovery contest window.
4. Disabling a scheme MUST NOT strand funds: a disabled scheme remains verifiable for a governance-published migration window, and accounts holding it get a forced-migration path rather than a freeze.
5. Invariant test suite that attempts each forbidden parameter change and asserts rejection.

**AX-A7:** every forbidden change rejected on a private chain with a unanimous witness vote; permitted agility changes still succeed; the invariant list published in BSIP-144.

### WP-A10 `core/pqa10-fork-ladder` [P0-Blocking, amends 9.1 and 10.1]

Commits:
1. Split the coordination event. **Fork 1 (minimal):** variant key and signature types, authority verification, PQ block and witness signing, PQ memos, fee and size limits, state anchor. Nothing else.
2. **Fork 2 (optional, later):** protected profile, delays, recovery commitments, vault accounts, light profile.
3. **Fork 3 (governance-gated):** sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-ops disable, each on its own vote as BTS-PQ-1 already requires.
4. Binding scheduling rule from the repository: hardening MUST NOT delay the ECDSA exit. Any A-branch not merged and green at the Fork 1 gate slips to Fork 2 or later, except A0, A1, A2, A4, A6 and A7, which are Fork 1 conditions.

**AX-A10:** Fork 1 activates on a private chain with only the minimal set merged; Fork 2 features absent and correctly rejected; fork ladder published with gate conditions.

### WP-A13 `core/pqa13-commitment-reveal` [P1, amends S-2 and 4.3]

BTS-PQ-1 S-2 resolves public keys from authority. That is incompatible with hash-committed authorities, where the authority holds only a commitment.

Commits:
1. Amend S-2: when the satisfying authority entry is variant tag 4 (commitment), the signature envelope MUST carry the revealed public key, and verification MUST check the revealed key against the commitment before verifying the signature.
2. Reveal-window rules made explicit: key rotation invalidates outstanding reveals; a reveal is bound to the transaction digest and chain id; a revealed key MUST NOT be reusable across accounts.
3. Commitment size and encoding fixed to match the existing 33-byte-compatible layout decision, with the hash-family rule from A6 applied.
4. Reveal races enumerated and handed to WP-A9 for model checking before this branch may merge.

**AX-A13:** commitment-mode spend verifies; a mismatched reveal is rejected; rotation invalidates a pending reveal; model checker reports no reveal-race violation.

### WP-A8 `core/pqa8-protected-profile` [P1, opt-in, Fork 2, own BSIP]

Adopted as an **optional high-assurance profile**, never as a requirement for ordinary accounts. This is the deliberate compromise between the repository's mandatory state machine and BTS-PQ-1's UX position.

Commits:
1. Owner-change delay with cancellation by a recovery key whose public form is a commitment, not a bare public key.
2. Recovery flow that is itself delayed and contestable by the owner. A contest **freezes** rather than transfers. Optional guardians resolve a contest.
3. Spent-recovery-key tracking so a recovery key cannot be replayed.
4. Sentinel registration for notification of pending owner changes.
5. Vault accounts: withdrawal delay on funds held under the vault, with the honest statement that liquid funds outside a vault are not protected from a stolen active key.
6. Light profile for active authorities: seed-derived per A11 high-value tier, as the cost alternative to a high-assurance owner tier. It MUST NOT weaken the owner tier.
7. Recovery commitment: SHOULD for new accounts, MUST for accounts opting into the protected profile, MUST for witness and institutional accounts. Not MUST for ordinary accounts.
8. All state transitions gated on WP-A9 models passing first.

**AX-A8:** every property in A9 holds; a stolen owner key cannot complete a takeover during the delay; a stolen recovery key cannot take an account, only freeze it; a misconfigured guardian set cannot permanently lock an account without a published exit path; UX review sign-off recorded.

---

## A5. Cross-repo and client work

### WP-A9 `x/pqa9-formal-models` [P0-Parallel, gate on A8, A13 and BSIP-144]

Commits:
1. `formal/pq_account_security/model_check.py`: explicit-state breadth-first model checker, plain Python 3, model and properties in one file, runs with `python3 -I`, exits 0 only if every property holds.
2. `formal/pq_account_security/PQAccountSecurity.tla`: the same model in TLA+, single record state, set-valued successor operator.
3. `tlc_check.sh`: runs **every** configuration of the Python model through TLC and requires **exactly the same distinct-state count**. Two implementations of the same model cross-check each other; a disagreement fails CI.
4. Property classes: safety invariants; action properties; and reachability of a good state from every frozen state, expressed as an invariant running a bounded breadth-first search from each frozen state, since branching-time reachability is not directly expressible in TLC.
5. Scope, minimum: BSIP-144 freeze and assisted-recovery policy, A13 reveal window, A7 governance invariants, sunset guard, and the full A8 protected profile.
6. `.github/workflows/formal-model.yml` on every push, TLA+ tools pinned by SHA-256.

**AX-A9:** both checkers agree on state counts for every configuration; all properties hold; CI red if either checker disagrees; **no A8 or A13 merge without this gate green.**

### WP-J6 `js/pqa6-hardening` and WP-P5 `py/pqa5-hardening` [P0-Parallel]

Commits, both repos:
1. Mirror A1 canonical parsing and uniqueness rules exactly. Shared negative-vector corpus from `x/interop-matrix`.
2. Mirror the no-downgrade exact-component-set rule.
3. Mirror A11 KDF tiers and entropy floor.
4. Reproduce the A5 canary from the published seed as an interop test.
5. Extend the BTS-PQ-1 Section 13 library contracts with three new surfaces: `getAnchorStatus()`, `getProtectionStatus()`, `getSchemeStatus()` returning enabled and disabled schemes plus the last-family invariant state.
6. UI kit additions: disagreement incident banner, anchor-match indicator, protection-profile badges, delay and contest countdowns.

**AX-J6 / AX-P5:** byte-identical rejection behavior with core on the shared negative corpus; canary reproduced; new contract surfaces render against fixture API responses.

---

## Appendix A-Delta. Amendments to BTS-PQ-1

| BTS-PQ-1 section | Amendment |
|---|---|
| 1 Executive Mandate | Add security-target and retraction discipline (A14). Add the rule that hardening never delays the ECDSA exit (A10). |
| 2.1 Guidance baseline | All citations reconciled and dated (A12). |
| 2.2 Inventory | Add row: legacy ECDH variable-time scalar multiplication, classical side channel, P0-Blocking, fixed pre-fork (A0). |
| 3.1 Algorithm selection | One primary KDF fixed by decision record; hash-family separation rule added (A6). |
| 3.2 S-2 | Amended to permit a revealed public key in the signature envelope for commitment-mode authorities (A13). |
| 3.2 S-3 | Checkpoints and snapshots now require a normative canonical `state_hash` and a signed history anchor (A4). |
| 3.2 S-4 | New-era identifier floor of 256 bits; RIPEMD-160 legacy-only (A6). |
| 4.3 State mitigations | Hash-committed option now has explicit reveal-window invariants, model-checked (A13, A9). |
| 7.2 Wallets | Tiered Argon2id floors, 80-bit entropy floor, account-bound salt, zeroization (A11, A3). |
| 8.3 FIPS posture | Consensus verification requires two independent implementations, pinned and statically linked, with disagreement telemetry (A2). |
| 9.1 Branch topology | Two-human review gate for agent-authored crypto commits; adversarial review log (A3). |
| 10.1 Phases | Fork ladder replaces the single coordination event (A10). |
| 10.2 Gates | G1 adds A0, A1, A2, A4, A6, A7, A9, A12 as conditions. G2 adds the canary drill and the model-checked freeze/recovery policy. |
| 11 Risk register | New rows: implementation backdoor, governance capture, anchor split, reveal race, overlong-encoding malleability. |
| 11.1 Agility rules | Agility now bounded by consensus-enforced invariants (A7). |
| 13 Library contracts | Three new surfaces plus UI-kit incident and protection indicators (J6, P5). |

## Appendix A-Reject. Explicitly not adopted, with reasons

| Repository position | Rejected because |
|---|---|
| Dual-family signatures mandatory for every value-bearing authority | 7.8 kB to 29.8 kB hash-based signatures per authority destroys block-space economics at 2 MB blocks. Retained as an opt-in high-assurance tier under A8 with a fee warning. |
| SLH-DSA in the default consensus path | Non-CNSA, and institutional counterparties score against CNSA 2.0. Opt-in escape hatch only, per BTS-PQ-1 5.2. |
| 33-byte commitments as the default authority representation | Reveal races are a new bug class. Full keys remain default; commitments stay opt-in with model-checked invariants. |
| HKDF-SHA-512 as primary combiner KDF | CNSA 2.0 alignment favors SHA-384. One primary KDF, recorded once. |
| SP 800-208 excluded outright | The state-reuse objection applies to account keys and backup-restorable signers, not HSM-counter release signing. LMS retained for releases, prohibited for any network-attached or restorable signer. |
| Recovery commitments mandatory for all new accounts | UX and adoption cost. SHOULD for ordinary accounts, MUST for protected, witness and institutional accounts. |
| Citing IR 8547 as an initial public draft | Superseded status must be reconciled, not carried forward (A12). |

## Appendix A-AX. Acceptance test index

| ID | Gate |
|---|---|
| AX-A0 | 500-pair compatibility, timing test with positive control, pre-fork point release |
| AX-A1 | Negative corpus rejected, 1M fuzz clean, re-serialization byte-identical |
| AX-A2 | KATs on both verifiers, fault detection, disagreement alerting, validation and replay budgets |
| AX-A3 | Two-human gate enforced, 7 nights green, reproducible build match, zeroization |
| AX-A4 | Two serializers agree on `state_hash`, corrupted state rejected, snapshot sync matches replay |
| AX-A5 | Canary reproduced in three languages, testnet claim triggers emergency path |
| AX-A6 | Family separation asserted, dual-family recovery vectors, no SHA-1 consensus path |
| AX-A7 | Every forbidden parameter change rejected under unanimous vote |
| AX-A8 | Stolen owner cannot take over, stolen recovery only freezes, no permanent lock without exit |
| AX-A9 | Python and TLC state counts equal for every configuration, all properties hold |
| AX-A10 | Fork 1 activates minimal-only, Fork 2 features correctly rejected |
| AX-A11 | Floors and entropy enforced in three repos, identical seeds |
| AX-A12 | No unreconciled citation in any BSIP |
| AX-A13 | Commitment spend verifies, mismatched reveal rejected, rotation invalidates, no race |
| AX-A14 | Security-target and retractions published and human-reviewed |
| AX-J6 / AX-P5 | Byte-identical rejection behavior, canary interop, new contracts render |

## Appendix A-BSIP. New proposal placeholders

| BSIP | Title | WP |
|---|---|---|
| 145 | Canonical state hash and post-quantum history anchor | A4 |
| 146 | Dual-implementation consensus verification and disagreement telemetry | A2 |
| 147 | Canonical PQ encoding rules and hybrid no-downgrade rule | A1 |
| 148 | Governance-bounded crypto-agility and consensus invariants | A7 |
| 149 | ECDSA canary and emergency sunset path | A5 |
| 150 | Protected account profile: delays, recovery, contest, guardians, vaults, light profile | A8 |
| 151 | Hash-family separation and new-era identifier floor | A6 |
| 152 | Commitment-mode reveal window | A13 |

Numbers are placeholders; the content mapping carries if the real numbers differ at submission.

## Appendix A-Merge. Merge order

Pre-fork and independent: **A0** ships alone on the legacy line. **A12**, **A14**, **A3** start week 1 in parallel. **A9** starts before A8 and A13 and gates them.

C++ trunk: `pq0` → `pq1` → **A1** → **A2** → **A6** → `pq2` → **A13** → **A4** → **A7** → **A10** → `pq3` → **A5** enforcement → `release/7.1.x-PQ`. **A11** merges around the critical path. **A8** lands after Fork 1, gated on A9 and its own vote.

Clients: J6 and P5 stack on the existing J2 and P1 branches and consume the shared negative corpus through `x/interop-matrix`, so no client branch waits on a foreign merge.

Fork 1 gate conditions: A0, A1, A2, A4, A6, A7, A9, A12 merged and green, plus every existing BTS-PQ-1 Gate G1 condition. Everything else slips rather than delaying the exit from secp256k1.
