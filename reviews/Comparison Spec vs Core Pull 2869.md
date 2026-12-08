[12/6/26 2:13 PM] Abit More: Please comment in https://github.com/bitshares/bitshares-core/pull/2869


# Analyis of Abit's pull 2869 vs BitShares_PQC_Build_Specification.md via Qwen4-Max at https://chat.qwen.ai follows: 


I pulled PR 2869, the full xiao93 review of 18 Nov 2026, the commit messages, and the three companion documents on the head branch (`PQ-STATUS.md`, `PQ-MIGRATION.md`, `PQ-REVIEW-FINDINGS.md`, plus `hardfork.d/PQ_0.hf`). Your own 6 Dec comment attaching the BTS-PQ-1 PDF is the last activity in the thread.

---

# Part I. Review: BTS-PQ-1 against PR 2869

## What PR 2869 actually is

| Fact | Value |
|---|---|
| Title / author | "Post-Quantum", opened by `abitmore` 3 Oct 2026 |
| Head / base | `pi314x:pq-hardfork-review` into `hardfork`, head `9181758` |
| Milestone | 8.0.0 Protocol Upgrade Release, due 30 Jun 2027, status In progress |
| State | Open, no reviews registered, no labels, not mergeable |
| Builds? | **No, deliberately.** `fc/crypto/pqc.*`, `vendor/pqclean/`, `fc::pq_gated`, `fc::raw::pq_format` live in the fc submodule, which is pinned to upstream fc and lacks them. 33 files under `libraries/` include those headers. Seven fc commits must merge upstream first. |
| Algorithms | **ML-DSA-65 signatures, ML-KEM-768 memos and P2P.** Not 87/1024. |
| Activation | Two gates: compile-time `HARDFORK_PQ_0_TIME` (placeholder `1893456000` = 2030-01-01) **and** committee `optional<bool> pq_serialization_active`, default unset |
| Evidence claimed | 620/620 then 621/621 `chain_test`; 354 ACVP KAT checks; replay of 35,003 real mainnet blocks reproducing recorded ids and merkle roots |
| Review | xiao93, 18 Nov 2026: one P0, nine P1, eight P2. "I do not think it is mergeable as it stands." |

The important thing about this PR is not its algorithm choice. It is that **it has already been broken and repaired in ways our specification has not yet imagined.** `PQ-REVIEW-FINDINGS.md` is a catalog of 41 defects, and its opening line is the single most valuable sentence in either artifact:

> A value that depends on the serialization format was captured, or cached, at a moment when that format did not correspond to the item being handled.

Ten sites had that bug. Finding 34 made the chain unjoinable after activation. Finding 40 made a node unable to sync mainnet from genesis **with no hardfork involved at all**, and it survived 34,997 sampled blocks, eleven devnet runs, a green 602-case suite and two full re-reviews. Three blocks out of 35,000 found it.

## Where BTS-PQ-1 is demonstrably wrong or dangerous

These are not stylistic differences. Each is a defect the PR has already paid for.

**1. S-3's "the wire/JSON format gains a version field" is finding 40 waiting to happen.**
Adding a version field to `signed_transaction` or `signed_block`, or converting `public_key_type` to `fc::static_variant` without a gate, changes the encoding of structures that have existed since genesis. `FC_REFLECT` field order is wire order. The PR did exactly this to `witness_create_operation` and `witness_update_operation`, and the result was:

```
Unable to set tag '31' when the number of supported tags is 1
Error unpacking field extensions -> transaction -> signed_block
```

Immediate failure, not post-activation. Our S-1/S-2/S-3 as written would produce this class of break across every authority-bearing operation. The PR's replacement is a thread-local `fc::raw::pq_format` plus `fc::pq_gated<T>` that emits **zero bytes** in legacy mode, not even an empty-optional marker, with hand-written `pack`/`unpack` wherever reflection would append unconditionally. Our spec has no equivalent mechanism and must adopt it wholesale.

**2. "Native ML-DSA verification is comparable to or faster than ECDSA verification" is contradicted by measurement.**
`pqc_load_test`, one core, `-O2`:

| | secp256k1 | ML-DSA-65 |
|---|---|---|
| verification | 79 us (a key *recovery*) | 224 us |
| signing | 53 us | 814 us |
| keygen | — | 233 us |
| bytes on wire | 65 | 5261 (3309 sig + 1952 key) |
| transfers per 2 MB block | 14,463 | 392 |

Per-signature verification is roughly 2.8x slower, not faster. Our conclusion survives anyway, but for a different reason: a **full 2 MB PQ block validates in 0.08 s of one core, under 3% of the 3-second slot**, and Graphene verifies in parallel on top. The correct statement is "aggregate block validation is cheap, per-operation verification is slower, throughput collapses on bandwidth." Our spec asserts the right conclusion from a wrong premise, and a reviewer with a benchmark will destroy the premise. Also missing from our spec: signing at 814 us is 15x classical and lands on a phone or hardware wallet, not on a validator.

**3. Our transition model and our sunset metric both count the wrong thing.**
The PR states the theorem plainly: `migrate_wallet()` adds a PQ key alongside the classical one at equal weight, so either signature alone authorizes, and **against a quantum adversary that is exactly as strong as no PQ key at all.** Only `migrate_wallet_pq_only()` changes the security property.

Our Section 3.4 says "mixed classical/PQ authorities are valid during the transition," and Gate G2(a) requires "90 percent of active-account value migrated to PQ authorities." A chain where every account ran the equivalent of `migrate_wallet()` passes that gate and is not post-quantum safe. The metric must count authorities where classical keys **cannot** reach threshold.

xiao93's P1-1 extends the theorem to consensus: `validate_block_header` accepts a classically-signed block from a witness that has registered a PQ key, simply because `witness_pq_signature` was left empty. Production refuses, validation permits. Registering a witness PQ key therefore changes nothing. Our spec's witness path has the same hole by omission.

**4. Our P2P handshake has the bug the PR already fixed.**
Section 7.1 specifies "ML-KEM-1024 encapsulation to the peer's static PQ key combined with the X25519 exchange." One direction. ML-KEM is not commutative. The PR's `stcp_socket` implementation hashes ECDH plus **both directions'** secrets, ordered by public key, and the reviewer flagged that the header comment still described the single-secret version. Our spec describes the broken version normatively.

**5. BSIP-144's recovery policy rests on the thing that will be broken.**
Our freeze/recovery text allows "signed legacy message verified by the arbitration/committee path, or the account's brainkey presented out-of-band." `PQ-MIGRATION.md` closes that door: after the break, possession of the classical key identifies everyone, so no recovery path built on it survives; any deadline must fall strictly before the break and must bind whether or not the owner acted. Our recovery mechanism is built on classical proof of possession and our sunset is conditional on adoption. Both need to change.

**6. One compile-time fork gate, no governance flag, no latch, and an unmentioned build hazard.**
Our `HARDFORK_BTS_PQ_1_TIME` is a single constant. The PR's two-phase model is better, and it surfaced something our spec never considers: **the hardfork date participates in every block's serialization format.** Two binaries built with different dates disagree about the id of block 1 and cannot open each other's chains. It presents as `unlinkable_block_exception` or an assert on `head_block_id() == next_block.previous`, which reads like data corruption and is not. It cost the author an afternoon because the date was recorded nowhere. xiao93's P1-2 adds that the committee flag can be turned back off, changing the wire format of subsequent blocks.

**7. fc work staged inside core.**
Our Section 9.2 says fc and graphene changes land inside bitshares-core and its submodule trees, and Appendix B has pq0 and pq1 landing early and independently in core. That is precisely the staging error that makes PR 2869 unbuildable and unreviewable. fc must merge upstream first, the pin must move to a published commit, and no core branch may claim green tests against an unpublished submodule.

## Where BTS-PQ-1 is ahead and must not regress

| Area | BTS-PQ-1 | PR 2869 |
|---|---|---|
| Parameter sets | ML-DSA-87 / ML-KEM-1024, CNSA 2.0 | ML-DSA-65 / ML-KEM-768, no CNSA claim |
| HTLC hashlocks | Correctly flags ripemd160/hash160 at 2^80 quantum preimage | Surface table says hashing needs "no action needed" because Grover halves SHA-256 to ~128-bit. **Too coarse. Do not adopt.** |
| Confidential operations | Full deprecation with stakeholder plan and 12-month exit | Not addressed; `secp256k1-zkp` absent from the surface table |
| `balance_claim` | Sunset with 24-month notice | Not addressed |
| P2P | Noise pattern, ML-DSA node identities, transcript-signed downgrade protection, 5000-5099 negotiation | Hybrid KEM, off by default, **no version negotiation**, `--enable-pq-p2p` isolates the node |
| Key continuity | Brainkey-compatible HKDF derivation, no new backup | Independent PQ keygen, separate backup, `dump_pq_private_keys()` |
| Governance readiness | Gate G1 with exchange conformance, explorers, client libraries | Witnesses and committee only |
| TLS / supply chain | RFC 10024 hybrid groups, CBOM, LMS release signing | Not addressed |
| State bloat | Computed economics, hash-committed option, fee package | Sizing note only |

On brainkey derivation, note the nuance. The reviewer praises "not deriving PQ signing keys from a classical secret." Our HKDF construction derives both families from a shared master seed with role separation, which is not the same thing: recovering a classical private key from a public key does not reveal the brainkey. But it does mean one seed compromise loses both families, and the two legs of our hybrid signature are not independent against seed compromise. Our spec must say that out loud and support an independent-entropy path.

## The parameter-set decision, with arithmetic

The PR pins ML-KEM-768 for memos because **the memo carries no algorithm tag**, and `account_options::validate()` rejects 512 and 1024 outright. xiao93's P1-4 is that signing keys are *not* similarly pinned, so ML-DSA-44, ML-DSA-87 and a length-matching ML-KEM key can all be written into `pq_key_auths`. The lesson generalizes: any structure without an algorithm tag must pin exactly one parameter set, and widening requires making the construction algorithm-aware first.

Our spec keeps 87/1024. The cost, using the PR's own measurement method:

| Envelope | Bytes per signer | Transfers per 2 MB block | tx/s at 3 s |
|---|---|---|---|
| ML-DSA-65, key embedded (PR as built) | 5,261 | 392 | 131 |
| ML-DSA-87, key embedded | 7,219 | ~282 | ~94 |
| ML-DSA-87, key resolved from authority | 4,627 | ~434 | ~145 |

The PR pays for the key twice: once in `pq_key_auths` state, once in every signature. That is a design choice, not a necessity, and it costs about 35% of throughput. Our Appendix D figures already assume no embedded key, but our spec never states the prohibition. It must.

---

# Part II. Formal Build Specification

```
BUILD SPECIFICATION AMENDMENT · BTS-PQ-1-A2
BitShares Post-Quantum Migration
Adoption of PR bitshares/bitshares-core#2869 and its review record

Revision 1.0 · December 2026
Amends: BTS-PQ-1 Revision 1.0, and amendment BTS-PQ-1-A1 where noted
Sources: PR #2869 head 91817582955ed6aa414742b549ee55180fe77cd9
         xiao93 review, 18 Nov 2026 (issuecomment-6994595253)
         PQ-STATUS.md, PQ-MIGRATION.md, PQ-REVIEW-FINDINGS.md,
         libraries/chain/hardfork.d/PQ_0.hf, commit messages
Status: Draft for review. Changes no algorithm selection.
```

## B1. Mandate and precedence

This amendment imports the engineering doctrine that PR 2869 acquired by being broken. It is binding on the same agentic build system under the same reading rules: RFC 2119 keywords, one work package per branch, one logical change per commit, no branch mixes repos, no branch merges with a failing acceptance test.

**Precedence.** This amendment wins over BTS-PQ-1 for the sections listed in Appendix B-Delta. External standards still win over both. Where this amendment and PR 2869 conflict on **algorithm selection, CNSA posture, HTLC hash analysis, confidential-operations deprecation, P2P authentication, or key continuity**, BTS-PQ-1 wins and the divergence is recorded. PR 2869 is a source of mechanism and defect doctrine, not of policy.

**Governing invariant, to be quoted in every branch README touched by this amendment:**

> A value that depends on the serialization format MUST be computed under the format that corresponds to the item being handled, at the moment it is handled, and MUST NOT be captured or cached under any other format.

**Second governing invariant:**

> A post-quantum key added alongside a still-sufficient classical path is not protection. Only a configuration in which classical material alone cannot satisfy the authority changes the security property.

## B2. Work package index

| WP | Branch | Repo | Label |
|---|---|---|---|
| B0 | `fc/pqb0-upstream-first` | fc | P0-Blocking, first |
| B1 | `core/pqb1-gated-wire` | core | P0-Blocking |
| B2 | `core/pqb2-format-invariants` | core | P0-Blocking |
| B3 | `core/pqb3-serve-fidelity` | core | P0-Blocking |
| B4 | `core/pqb4-activation` | core | P0-Blocking |
| B5 | `core/pqb5-sig-envelope` | core | P0-Blocking |
| B6 | `core/pqb6-algorithm-pinning` | core | P0-Blocking |
| B7 | `core/pqb7-authority-class` | core | P0-Blocking |
| B8 | `core/pqb8-migration-ladder` | core | P1, own fork |
| B9 | `core/pqb9-address-auths` | core | P0-Blocking |
| B10 | `core/pqb10-api-compat` | core | P0-Blocking |
| B11 | `core/pqb11-memo-correctness` | core | P0-Blocking |
| B12 | `fc/pqb12-conformance` | fc | P0-Blocking |
| B13 | `x/pqb13-replay-doctrine` | core | P0-Blocking, ship gate |
| B14 | `core/pqb14-wallet-arith` | core | P0-Parallel |
| B15 | `x/pqb15-status-discipline` | all | P0-Parallel |
| B16 | `core/pqb16-gates-and-proposals` | core | P0-Blocking |
| J7 | `js/pqb7-protocol-fidelity` | bitshares-js | P0-Blocking |
| P6 | `py/pqb6-protocol-fidelity` | python-bitshares | P0-Blocking |

---

## B3. Repository and wire-format foundations

### WP-B0 `fc/pqb0-upstream-first` [P0-Blocking, before any core PQ branch]

Amends Section 9.2 and Appendix B. The fc track is a first-class repository track, not a submodule edit inside core.

Commits:
1. Move every primitive (`fc/crypto/pqc.*` or the BTS-PQ-1 equivalents, `fc::pq_gated`, `fc::raw::pq_format`, vendored PQ tree, KAT corpus) into a branch on `bitshares/bitshares-fc`, rebased onto fc master, conflict-free.
2. Publish that branch and open the fc PR. **No pin may reference a personal fork.**
3. Core submodule pin moves only to a commit that exists upstream.
4. Add a CI check that fails if the submodule pin is not reachable from an upstream branch.
5. Add a `BUILD-STATUS.md` stating, in plain terms, whether the tree compiles, and if not, exactly which upstream merge it waits on.

**AX-B0:** core builds and the full suite runs from a clean clone with no local submodule overrides; the pin is upstream-reachable; a deliberately unpublished pin fails CI.

### WP-B1 `core/pqb1-gated-wire` [P0-Blocking]

Replaces S-3's version field. This is the largest single correction in this amendment.

Commits:
1. `fc::raw::pq_format { legacy, current }` as a thread-local defaulting to `legacy`, with an RAII `scoped_pq_format`.
2. `fc::pq_gated<T>`: in `legacy` it emits **zero bytes**, no length prefix and no empty-optional marker; in `current` it emits the field normally. In `legacy`, unpack consumes nothing and leaves the field empty **even when the in-memory object holds PQ data**.
3. Every new field on every genesis-era structure wrapped in `pq_gated`. Enumerate them in a committed table: `authority.pq_key_auths`, `account_options.pq_memo_key`, `memo_data.pq_ciphertext`, `signed_transaction.pq_signatures`, `signed_block.witness_pq_signature`, `witness_create_operation.new_pq_signing_key`, `witness_update_operation.new_pq_signing_key`, `chain_parameters.extensions.pq_*`.
4. **Hand-written `pack`/`unpack`** for any genesis-era operation whose reflection would otherwise append unconditionally, starting with `witness_create_operation` and `witness_update_operation`. Fields stay reflected so JSON and field-name machinery still see them; only the binary encoding is gated.
5. **Prohibit** adding a version field to any genesis-era structure. Format selection is carried by the gating mechanism and chain state only.
6. Append-only rule enforced by a CI diff check: no new operation type numbers, no new object type numbers, no reordering of existing reflected fields. `witness_object.pq_signing_key` and every other new object field append at the end.
7. Reserve and append an exception code for invalid PQ signatures, following the PR's `tx_invalid_pq_signature` (4010008) pattern; reserve a contiguous range in the BTS-PQ-1 numbering plan.
8. Legacy byte-identity asserted **directly, field by field, for every gated structure, including when the object holds PQ data**. Not inferred from a successful round trip.

**AX-B1:** for every gated structure, `pack_legacy(obj_with_pq_data) == pack_legacy(obj_without_pq_data)` byte for byte; the append-only diff check passes; a synthetic pre-PQ encoding of every touched operation unpacks unchanged.

### WP-B2 `core/pqb2-format-invariants` [P0-Blocking]

Commits:
1. Single centralized predicate `database::is_pq_serialization_active()`. The PR had the same test copy-pasted at six sites, which is why the API layer was missed. Grep gate: no second inline copy anywhere.
2. Format-tag every cache holding a format-dependent value, and recompute when the format changes. Minimum set, from findings 34 to 37: block id, calculated merkle root, transaction packed size, recovered signee set. Add any cache introduced by BTS-PQ-1's variant types.
3. Format at decode is decided by **byte-exact buffer consumption plus the recorded id**, never by chain state, because at arrival head genuinely is not the block's predecessor (finding 33).
4. `block_database` reads try both formats and let the recorded id decide. A format mismatch MUST NOT be treated as a corrupt index and MUST NOT truncate the database.
5. `transaction::id()` and `sig_digest()` honour the ambient format rather than a `legacy` default.
6. Set the format explicitly at every thread boundary: block application, p2p receive, p2p broadcast, witness plugin **before** `generate_block()` advances head, database API, network broadcast API. The API runs on its own thread and inherits nothing.
7. Structural validity checks MUST NOT sit behind `skip_transaction_signatures` or any other skip flag. Whether a transaction may carry a field at all is structural, in the same category as `validate()`.
8. Publish a completed audit table: every cache, every thread boundary, every format capture site, with the moment it captures and why that moment is correct.

**AX-B2:** a receiving node logging a block before applying it records the same id as the producer; a chain that activates mid-run stays joinable; the audit table is committed and reviewed; no inline activation predicate survives the grep gate.

### WP-B3 `core/pqb3-serve-fidelity` [P0-Blocking, closes review P0-1]

Commits:
1. `application_impl::get_item` MUST NOT re-pack a historical block under the current global properties. Either serve the raw stored bytes, or pack both ways and emit the encoding whose `id()` matches the stored id. This is the inverse of `unpack_block_checked`.
2. Same rule for API reads of historical transactions: `get_transaction_hex` and friends MUST use the transaction's own format, not current chain state.
3. Confirm and document `get_block_time(genesis)` behaviour for block 1's `previous` on a chain that is PQ-active from genesis.
4. Confirm whether chainbase persists objects through the same `fc::raw` packers; if it does, document that format gating affects database load and that replay is the upgrade path.

**AX-B3, the activation-window test, mandatory and new:** on a chain whose genesis does **not** set the activation flag, produce transaction-bearing blocks after the hardfork time but before the parameter is set, then flip the parameter, then serve those window blocks via `get_item` and p2p, and assert the bytes and ids are identical to what was written to the block log. A fresh-genesis devnet with the flag on from block 1 cannot catch this and MUST NOT be accepted as coverage.

### WP-B4 `core/pqb4-activation` [P0-Blocking]

Commits:
1. Two-phase activation: compile-time `HARDFORK_BTS_PQ_1_TIME` guarded by `#ifndef` so it can be overridden without editing the file, **and** a committee parameter `pq_serialization_active` as `optional<bool>` defaulting unset, settable in genesis `initial_parameters.extensions`.
2. **Latch the parameter.** Once true, committee updates MUST NOT set it false or clear it. Reverting the format is its own hardfork, not a toggle. Closes P1-2.
3. **Remove the build-date hazard by construction.** The serialization format decision MUST derive from on-chain state, with the hardfork time recorded in chain state at genesis or activation, not from a compile-time constant that can differ between builds. Where a compile-time constant remains, add a format fingerprint to the database version and the peer handshake so mismatched binaries fail with an explicit diagnostic instead of `unlinkable_block_exception`.
4. Devnet documentation: overriding the date, setting it before the genesis timestamp, and **recording the date a devnet chain was built with alongside its genesis file**.
5. Reject any PQ-bearing operation in evaluators before both gates pass, on every encoding path, not only the binary one.

**AX-B4:** two binaries built with different override dates either interoperate or fail with the explicit fingerprint diagnostic, never with a corruption-shaped error; a proposal clearing a latched parameter is rejected; the activation-window test of AX-B3 passes.

---

## B4. Signature envelope, algorithms and authority semantics

### WP-B5 `core/pqb5-sig-envelope` [P0-Blocking, amends S-2 and Appendix D]

Commits:
1. **No double payment.** When the authority holds the full public key, the signature envelope MUST NOT re-embed it. The envelope carries `{ algorithm_tag, key_ref, signature_bytes }` where `key_ref` is a varuint index into the authority's key list or a 32-byte key id derived from the canonical key encoding. Full-key embedding is permitted only in commitment mode (A13).
2. Exact-length validation at `validate()` and at the verifier entrance: a signature or key whose length is not exactly what the declared algorithm requires is rejected. For ML-DSA-87 that is 4627 and 2592. No `vector<char>` of unbounded length reaches a verifier.
3. Cap `pq_signatures.size()` at the authority-membership limit. Cap total signature bytes per transaction with a dedicated budget.
4. **Ordering rule:** cheap structural checks and required-key membership resolution run **before** any expensive cryptographic verification. The PR verifies every PQ signature before checking whether any was required, which is a mempool and p2p DoS surface because those paths use the body-size limit.
5. Count PQ signature bytes toward a dedicated budget, and state explicitly that `transaction::get_packed_size()` packs only the body, so `maximum_transaction_size` does not constrain signatures. Classical signatures may stay exempt; PQ signatures MUST NOT inherit a 65-byte assumption.
6. Delete any field that participates in identity, ordering or the wire format but not in verification or the canonical text encoding. The PR's `pq_public_key_type::legacy` is part of `operator==`, `operator<`, `FC_REFLECT` and the authority map key, yet `to_pqc()` drops it, `address()` does not hash it, and base58 does not encode it, so a JSON round trip silently changes identity and the duplicate-signature check misses it.
7. Deduplication defined on the canonical key identity, not on a struct with unused fields.
8. Enumerate every accepted encoding form. `from_variant` accepting a reflected `{algorithm, data}` object bypasses base58 validation; `validate()` MUST be called at the evaluator boundary on every key from every form.

**AX-B5:** identity round-trip invariants hold for every key and signature type in both text and binary; an over-length, under-length, wrong-algorithm or duplicate signature is rejected before verification; a transaction with a small body and 10,000 declared signatures is rejected cheaply; the fee quoted for a PQ operation is the fee the chain accepts.

### WP-B6 `core/pqb6-algorithm-pinning` [P0-Blocking]

Commits:
1. Per-surface pinned-algorithm table, committed and enforced in validators **and** evaluators: signing keys pinned to ML-DSA-87, memo keys pinned to ML-KEM-1024, witness signing keys pinned to ML-DSA-87, custom-authority keys pinned to ML-DSA-87.
2. Any structure carrying no algorithm tag pins exactly one parameter set. Widening requires making the construction algorithm-aware first, with an explicit tag and a migration rule, never "the length happened to match."
3. Remove free `algorithm` arguments from wallet key-generation helpers.
4. A length-matching key from a different family is rejected, not accepted.

**AX-B6:** ML-DSA-65, ML-DSA-44 and a length-matching ML-KEM key are each rejected in account, witness and custom-authority paths; a memo key of the wrong parameter set is rejected with a message naming the reason.

### WP-B7 `core/pqb7-authority-class` [P0-Blocking, amends 3.4 and Gate G2]

Commits:
1. Consensus-level and wallet-level classification of every authority: `classical-only`, `mixed`, `pq-capable`, `pq-only`, `and-hybrid`. Publish the definition of each and state which ones change the security property.
2. Normative distinction: a **hybrid signature** requires both legs and is protection; a **mixed authority** where classical keys alone reach threshold is not. Our Section 3.4 text must carry this warning at the point where it permits mixed authorities.
3. Witness rule: once `pq_signing_key` is set, a block from that witness carrying only a classical signature MUST be rejected. Production and validation MUST agree. Closes P1-1.
4. Explicit clear-and-fallback policy for witness PQ keys, with the security consequences stated, and confirmed `valid()` semantics for the gated optional.
5. **Redefine Gate G2(a):** the 90% threshold counts active-account value whose authorities are `pq-only` or `and-hybrid`. Value in `mixed` authorities counts as unmigrated. The migration dashboard reports all five classes separately.
6. Wallet migration commands split into add-alongside and remove-classical, with the add-alongside command documented as **not protection** in its own help text.

**AX-B7:** a classically-signed block from a PQ-registered witness is rejected; the dashboard classes sum to total value; a synthetic chain where every account is `mixed` reports 0% migrated for gate purposes.

### WP-B9 `core/pqb9-address-auths` [P0-Blocking, amends Section 2.2]

Commits:
1. Add `authority.address_auths` to the CBOM as P0-Blocking. An account holding an address authority remains quantum-spendable through that path after migrating its keys. Our inventory omits it entirely.
2. `address(pq_public_key_type)` and a separate `migrate_address_auths_pq` command that replaces each classical entry with the address of a freshly generated PQ key **at the same weight**, leaving threshold arithmetic untouched.
3. It stays a separate command. The wallet does not know whose key an address hashed; if it belonged to a co-signer, replacing it removes their ability to sign silently. The command warns explicitly and requires confirmation.
4. The pq-only migration **refuses** on accounts holding address authorities rather than reporting false success, and the refusal names a step that exists.
5. The refusal checks the account's **current** authority, not the authority being built. The PR's assertion was written against the freshly constructed object, which never copies `address_auths`, so it could not fire under any input and the migration silently dropped them.

**AX-B9:** an account with an address authority is refused by the pq-only path; the address migration preserves weights and thresholds; the refusal fires on a real account fixture; a co-signer warning is emitted and tested.

---

## B5. Interfaces, memos and clients

### WP-B10 `core/pqb10-api-compat` [P0-Blocking, amends S-2 and Section 13]

Commits:
1. **Prohibition:** no published RPC or wallet method may change arity. A trailing parameter with a C++ default does nothing over RPC; the wallet API applies no default arguments, so every existing caller fails with "too few arguments passed to method" (finding 41).
2. New capability under new names, following `create_witness_pq` / `update_witness_pq`. Existing signatures restored byte-for-byte, with a header comment recording why.
3. PQ-aware parallel methods returning PQ key types: `get_required_signatures_pq`, `get_potential_signatures_pq`, and `verify_account_authority` accepting PQ keys. Without these, third-party wallets sign classically after activation and see "missing authority" with no way to discover the required keys (P1-9).
4. `get_required_fees` and every size-priced operation compute fees under the chain's format on the API thread. The PR measured 154 bytes legacy against 157 current, quoting 515039 where the chain required 515332.
5. `broadcast_transaction_with_callback` registers under the id the chain will compute. In the PR the callback never fired and `broadcast_transaction_synchronous` waited forever.
6. Section 13 contracts gain: required-PQ-key discovery, authority security class, activation and latch status, and the migration deadline.

**AX-B10:** every pre-existing method signature unchanged; a size-priced operation quoted by the API is accepted by the chain; synchronous broadcast returns; a third-party-shaped client discovers required PQ keys without wallet-internal helpers.

### WP-B11 `core/pqb11-memo-correctness` [P0-Blocking, amends S-5 and 7.1]

Commits:
1. **Fail closed, never downgrade.** If PQ memo encryption throws, the operation fails. The PR's from/to swap path falls back to classical `set_message` even when the recipient published a PQ memo key, storing a requested-PQ memo in harvest-now-decrypt-later form.
2. **Sender-read asymmetry.** ML-KEM is not commutative; the sender holds nothing that reproduces the shared secret. Document that sent PQ memos cannot be re-read from chain. Either encapsulate to the sender as well, or keep a local plaintext copy. Plaintext MUST NOT be written on chain. Wallet history, support tooling and multi-device flows must be updated accordingly.
3. **Activation-aware path selection.** A hybrid memo written while the ciphertext field is still stripped on the wire is unreadable by everyone forever. The wallet checks activation before choosing the hybrid path. Note that BTS-PQ-1's PQ1 interim rides inside the existing `memo.message` byte field and is therefore immune; record this as a deliberate advantage.
4. **Secret before broadcast.** PQ memo key generation persists the secret to the wallet file before broadcasting the account update, with a backup command. A published memo key whose secret is lost makes all subsequent memos permanently unreadable.
5. Legacy memo derivation stays **byte-identical** to today's for classical recipients. The hybrid is additive.
6. **P2P bidirectional KEM.** Correct Section 7.1: combine ECDH with **both directions'** ML-KEM shared secrets, ordered canonically by public key. A single-direction construction gives the two peers different keys. Fix the normative text and any header comment describing it.
7. Cross-implementation vectors emit the memo **and the keys that produced it, including the KEM secret key**, so other implementations prove they agree on the key format, not just the formula. Key portability between CLI and browser is tested here.
8. A PQ-enabled node still peers with legacy nodes. The PR's `--enable-pq-p2p` with no negotiation isolates the node; our 5000-5099 negotiation must be tested against that failure.

**AX-B11:** encryption failure produces an error, never a classical memo; a legacy recipient derives a byte-identical AES key; both peers derive the same P2P key; a foreign implementation recovers the plaintext from the emitted vector alone; a PQ node and a legacy node stay peered.

### WP-J7 / WP-P6 client protocol fidelity [P0-Blocking]

Commits, both repos:
1. **Fee-schedule serialization.** bitsharesjs could not serialize any operation carrying a fee schedule, which is every committee parameter change. This is the actual blocker on activating the chain by vote.
2. **`proposal_create` correctness.** The PR records mangled `review_period_seconds` and `expiration_time` from that library. Fix and test.
3. **Governance path end to end:** build, sign, submit, approve and execute a committee parameter change from each client library, not only from `cli_wallet`.
4. Mirror B1 gating, B5 envelope rules and exact-length checks, B6 pinning, B11 no-downgrade.
5. Wider weight accumulator. The PR's wallet sums in `weight_type` (typically `uint16_t`) while the chain uses `uint64_t`; a sum above 65535 wraps and the wallet under- or over-signs. Cover `account_auths` and `address_auths`, not just key auths.
6. Import of an account's own PQ memo key reports it as the account's own, matching the classical `import_key` behaviour that includes `options.memo_key`.

**AX-J7 / AX-P6:** a committee parameter change executes end to end from each library; wallet and chain agree on authority satisfaction for weights above 65535 and for account and address authorities; byte-identical serialization against the shared corpus.

---

## B6. Evidence, migration policy and discipline

### WP-B12 `fc/pqb12-conformance` [P0-Blocking, strengthens AX-1]

Commits:
1. **Signature-generation reproduction**, not only verification. Run sigGen in both deterministic (`rnd` = 32 zero bytes) and hedged modes against ACVP vectors. Rationale to be quoted in the test README: reproducing a signature exactly is a stronger statement than verifying one, because a signer with wrong nonce derivation, domain separation or context encoding still produces signatures its own verifier accepts.
2. **Tampered verification vectors.** The PR uses 15 cases of which 12 are tampered: modified message, modified `z`, modified commitment, modified hint. A suite of valid signatures cannot detect a verifier that accepts forgeries.
3. **FIPS 203 §7.3 implicit rejection.** A malformed ciphertext must yield a pseudorandom secret, not an error.
4. Coverage for **every parameter set shipped**, not only the ones in use. If a set is built but uncovered, it is not shipped.
5. Benchmark discipline: optimized build, optimized classical baseline, core count and slot fraction stated. A Debug build handicaps only the PQ side and overstates the gap by more than double.
6. Publish the measured table in the spec, replacing the "comparable to or faster than ECDSA" claim with the measured per-operation ratios **and** the aggregate block-validation figure.
7. Sustained-load measurement on a real network remains open and is labeled open. A devnet cannot stand in for it.

**AX-B12:** sigGen reproduces NIST outputs byte for byte in both modes; every tampered vector is rejected; implicit rejection covered; every shipped set covered; the corrected performance text is merged.

### WP-B13 `x/pqb13-replay-doctrine` [P0-Blocking, ship gate, strengthens AX-3]

Commits:
1. Replace "replay succeeds" with **"replay reproduces each block's recorded id and merkle root."** The ids were computed by upstream code years ago and are not ours to choose.
2. Opt-in real-block-log replay enabled by an environment variable pointing at a block log, skipped by default so CI stays hermetic. The PR replays 35,003 blocks of which 27,809 carry transactions.
3. Prioritize `transfer_operation` coverage: `memo_data` lives inside it and it is the most common operation on the chain, so a gating mistake shows up in thousands of blocks rather than a rare corner.
4. **Full-suite run required before any merge.** The PR's API-format fix built cleanly and its three targeted tests passed; two lines in an unrelated test file knew better and only a full-suite run found them.
5. Fresh-genesis devnets are recorded as **incapable** of catching history-incompatibility defects, by construction. Both the replay gate and the AX-B3 activation-window test are required, not either.
6. Publish the fixtures in a chain-agnostic form so other Graphene chains consuming this work as prior art can run them.

**AX-B13:** recorded-id replay green on a real block log; the activation-window test green; full suite green; the coverage-limitation statement committed.

### WP-B8 `core/pqb8-migration-ladder` [P1, own fork, amends 10.2 and BSIP-144]

Adopt the PR's policy architecture, which is sharper than ours in four respects.

Commits:
1. **Two clocks.** Memos have no useful deadline other than now; every day between activation and adoption is permanent unrecoverable loss. Signatures are recoverable until the break, so a deadline is a real instrument there. Publish this asymmetry as the priority rationale.
2. **Mechanism table with honest verdicts**, committed to the BSIP: a fee differential cannot reach a dormant account because a dormant account pays no fees; mandatory re-key on next spend has the best cost/benefit and protects exactly the wrong population, since active accounts were never the ones at risk; refusing to credit classical-only authorities pushes migration to where a counterparty notices; only a deadline closes the gap.
3. **Ladder**, each step its own hardfork gate:
   - At activation: wallets publish a PQ memo key on first unlock and prefer PQ memos wherever the recipient has one.
   - At activation + 6 months: the first transaction an account sends carries a PQ authority added in the same transaction, bundled by the wallet, nothing blocked and nothing lost.
   - At activation + 6 months: a classical-only authority can no longer be the **recipient** of a transfer. Senders see it before signing, when a human is present.
   - At deadline D, no earlier than activation + 2 years: classical-only authorities stop authorizing. Balances untouched, account **frozen, not forfeited**.
4. **Deadline as a committee parameter**, settable long before it binds, visible to wallets, driving escalating warnings. Wallet warnings are the highest-value item per line of code and the only one that reaches people rather than transactions.
5. **Witnesses descheduled earlier**: a witness without a PQ signing key stops being scheduled at activation + 6 months, far earlier than the account deadline, because a classically-signing supermajority makes block history forgeable regardless of user adoption, and the population is small, professional and reachable.
6. **Recovery MUST NOT rest on classical proof of possession.** After the break, possession of the classical key identifies everyone. Amend BSIP-144: the deadline binds whether or not the owner acted, and post-deadline recovery evidence must be unrelated to the broken scheme. A frozen account can be restored later on such evidence; a drained one cannot.
7. State plainly that a chain which only flips the committee flag is not a post-quantum chain.

**AX-B8:** each ladder step rejects exactly what it should on a private chain; the deadline parameter is settable years ahead and visible to wallets; a classical-only recipient is refused with a pre-signing message; an unscheduled witness produces no blocks; the recovery path accepts no classical-signature evidence after D.

### WP-B16 `core/pqb16-gates-and-proposals` [P0-Blocking]

Commits:
1. Same activation gate in the **custom-authority evaluator** as in the account and witness evaluators, and therefore on proposal execution. JSON-RPC does not pass through the binary gating, so PQ keys can otherwise be committed to state before activation (P1-7). Inert state pollution is still an inconsistency the account path deliberately avoids.
2. Proposal execution: either add PQ key approvals and thread them through `is_authorized_to_execute`, or restrict PQ-only accounts to account-level approval and have the wallet enforce it. **Never pass a permissive `allow_pq` flag with an always-empty signature set** (P1-8).
3. Reject rather than ignore, everywhere, so a sender never believes a key took effect when it did not.

**AX-B16:** a pre-activation `custom_authority_create` carrying PQ keys is rejected via JSON-RPC and via proposal; a PQ-only account can authorize a proposal by a documented path; no permissive flag is paired with an empty set.

### WP-B14 / WP-B15 discipline [P0-Parallel]

Commits:
1. **Diff-scope audit.** No unrelated framework constant changes inside a PQ branch. The PR changed `GRAPHENE_DEFAULT_BLOCK_INTERVAL` from 5 to 3, which affects only the test fixture, moves six tests whose economic expectations were computed for a 5-second chain, and buys the feature nothing. It belongs in its own PR with those expectations recomputed as domain work.
2. **Prohibition on tuning test expectations to reach green.** Recomputing budgets, per-block pay and feed-lifetime-versus-block-count is domain work; adjusting numbers until the suite passes masks real regressions.
3. Genesis timestamp alignment to the genesis `block_interval` is correct and independent; keep it, drop the constant change.
4. **Status ledger** in every repo, with a three-way split: verified, not verified, and **verified but not reproducible from this tree today**. A measurement that was run against an unpublished dependency is labeled as such rather than presented as reproducible.
5. **Correction log.** When a rationale is superseded, quote the prior rationale and mark it wrong, as the PR does for finding 39. Do not silently edit.
6. English-only comments in these repositories. The PR carries German comments in four files whose technical content is worth keeping and whose language is not consistent with the tree.
7. Strike through numbered activation requirements as they complete, and keep the list honest about which items are governance rather than code.

**AX-B14 / AX-B15:** diff-scope check passes; status ledger published with the three-way split; correction log present; no non-English comments in changed files.

---

## Appendix B-Delta. Amendments to BTS-PQ-1

| Section | Amendment |
|---|---|
| 2.2 Inventory | Add `address_auths` as P0-Blocking. Add API-thread format capture, fee misquotation and broadcast-callback id divergence as verified defect rows. |
| 3.2 S-1 / S-2 | Variant conversion is permitted only under the gating mechanism. Signature envelope carries `key_ref`, not an embedded key, in full-key mode. Identity fields must be text-encoded or deleted. |
| 3.2 S-3 | **Version field removed.** Replaced by `pq_format` + `pq_gated` zero-byte legacy emission, hand-written packers, append-only reflection. |
| 3.2 S-4 | Unchanged. Do **not** adopt the PR's "hashing needs no action" line; our ripemd160 HTLC analysis stands. |
| 3.4 | Add the alongside-is-not-protection theorem and the five authority classes. |
| 4.1 | Replace "comparable to or faster than ECDSA" with measured per-operation ratios plus the 0.08 s aggregate block figure. Add client-side signing cost. |
| 4.2 | `maximum_block_size` is the throughput knob; `maximum_transaction_size` only clears key-bearing operations. Add exact-length checks, count caps, dedicated signature budget, cheap-checks-first ordering. |
| 7.1 | **Bidirectional KEM, canonically ordered.** Single-direction text is a defect. |
| 7.2 | Add independent-entropy path and the residual single-seed risk statement for brainkey derivation. |
| 8.3 / AX-1 | sigGen reproduction, tampered vectors, implicit rejection, coverage for every shipped set, optimized-build benchmark discipline. |
| 9.1 / 9.2 / App B | fc is a first-class upstream-first track. No personal-fork pins. No green claims against unpublished submodules. |
| 10.1 / 10.2 | Two-phase activation with a latched committee parameter. Gate G2(a) counts `pq-only` and `and-hybrid` only. Add the migration ladder and earlier witness deadline. |
| 10.2 BSIP-144 | Recovery must not rest on classical proof of possession; the deadline binds regardless of adoption. |
| 11 | New rows: format capture, history incompatibility, API arity break, build-date divergence, governance-tooling incapacity, algorithm downgrade by length match. |
| 13 | Add required-PQ-key discovery, authority class, activation and latch status, deadline, and governance-path capability. |
| App A | AX-3 strengthened to recorded-id reproduction plus the activation-window test plus a full-suite requirement. |

## Appendix B-Reject. Explicitly not adopted

| PR position | Reason |
|---|---|
| ML-DSA-65 / ML-KEM-768 as the target | Non-CNSA. BTS-PQ-1 keeps 87/1024. The PR's cost figures are a lower bound, not our budget. |
| Embedded public key in every signature | Pays for the key twice, costs ~35% of throughput. Permitted only in commitment mode. |
| "Hashing: no action needed" | Ignores ripemd160/hash160 HTLC preimages at ~2^80 under Grover. Our analysis is correct and stands. |
| P2P off by default with no negotiation | Isolates the node. Our 5000-5099 negotiation and transcript-signed downgrade protection are stronger. |
| Independent PQ keygen with a separate backup | Reintroduces the lost-key failure mode. Keep brainkey derivation, add the honest single-seed risk statement and an independent-entropy option. |
| Recovery by classical proof of possession | The PR's own migration document refutes it. Neither artifact should ship it. |
| Silence on zkp, `balance_claim`, TLS, CBOM, exchange readiness | Gaps in the PR, not positions. BTS-PQ-1 coverage is retained unchanged. |

## Appendix B-Merge. Ordering

`fc/pqb0-upstream-first` merges before any core PQ branch may claim a green suite. Then, in core: **B1** → **B2** → **B4** → **B3** → **B6** → **B5** → **B7** → **B9** → **B16** → **B10** → **B11** → consensus fork. **B12** runs in fc alongside B0. **B13**, **B14**, **B15** run from week 1 and gate every merge. **B8** lands after the first fork on its own vote. **J7** and **P6** stack on the existing client branches and consume the shared corpus, so no client branch waits on a foreign merge.

Fork activation additionally requires, beyond BTS-PQ-1 Gate G1: AX-B1, AX-B2, AX-B3, AX-B4, AX-B5, AX-B6, AX-B7, AX-B9, AX-B10, AX-B11, AX-B12, AX-B13 and AX-B16 all green, and the governance-path end-to-end test passing from at least one client library that is not `cli_wallet`.
