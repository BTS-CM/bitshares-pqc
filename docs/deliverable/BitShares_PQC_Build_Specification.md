# BitShares PQC Build Specification

## Page 1

B U I L D S P E C I F I C AT I O N & R O L L O U T P L A N · BT S - P Q
BitShares
Post-Quantum
Migration
A hard-fork build program carrying bitshares-core, fc,
graphene, bitshares-js and python-bitshares from secp256k1
to CNSA 2.0-aligned ML-DSA-87 and ML-KEM-1024 —
specified as a reviewable series of feature branches and
commits for an agentic build system, on the NSA / NIST 2026–
2035 schedule.
Target suite  ML-DSA-87 · ML-KEM-1024 · AES-256-GCM · SHA-384 · LMS
Repositories  bitshares-core / fc / graphene / bitshares-js / python-bitshares
Status  Revision 1.0 · December 2026
H A R D F O R K B T S - P Q - 1 · L E G A C Y S U N S E T 2 0 3 0 · D I S A L L O W E D 2 0 3 5


## Page 2

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 1
Contents
21. Executive Mandate and Scope
32. Guidance Baseline and Cryptographic Inventory
73. Target Cryptographic Architecture
94. Economics, Fees and State
115. Data Confidentiality: Memos and SNDL
136. Consensus-Integrity Deprecations
147. Transport, Wallets and Side Channels
158. Transport Security and Supply Chain
169. Work Packages, Branches and Commit Series
2110. Rollout Plan and Governance
2311. Risk Register and Crypto-Agility
2412. Prohibitions (Do Not Do)
2513. Library Contracts for the UI Rebuild
26Appendix A. Acceptance Test Index
26Appendix B. Branch and Merge Order
27Appendix C. BSIP Cross-Reference
27Appendix D. Verified Economics Computations
28Appendix E. References
30Appendix F. Domain separation strings


## Page 3

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 2
1. Executive Mandate and Scope
This document is a build specification, not a discussion paper. It is written to be executed by an autonomous
engineering agent (Nemotron 3.5 120B class, operating in an opencode environment with repository write access)
across the BitShares GitHub organization. The mission: migrate the BitShares blockchain ecosystem from
secp256k1 elliptic-curve cryptography to a CNSA 2.0-aligned post-quantum suite, delivered as a reviewable series
of feature branches and commits rather than one monolithic rewrite.
The plan is deliberately conservative in algorithm selection and deliberately aggressive in engineering hygiene.
BitShares is a live value-bearing network with dormant client repositories and an end-of-life toolchain; the binding
constraints are coordination capital, state growth, and ecosystem readiness, not raw cryptography. Every section
therefore pairs a cryptographic decision with the exact code paths, branch, and commit sequence that implements
it, and every number quoted in this document is machine-computed in the companion economics script and
reproduced in Appendix D.
Reading rules for the build agent
MUST / MUST NOT / SHOULD are used in the RFC 2119 sense and are binding. Each numbered work package (WP-x)
maps to one feature branch; each bullet inside a work package maps to one or more commits. Never mix repos in one
branch. Never merge a branch whose acceptance tests (AX-x) do not pass. When this document and an external standard
conflict, the standard wins; file a deviation note in the branch README and continue.
1.1 What changed since the original draft
The original draft proposed P-384 as an interim destination. That position is no longer defensible and is formally
rejected here. NIST IR 8547 (final, October 27, 2026) deprecates all quantum-vulnerable public-key algorithms
after 2030 and disallows them after 2035, regardless of key size: a P-384 hard fork would spend BitShares'
one-time consensus-coordination budget on an algorithm with zero quantum benefit. Separately, NSA advisory
PP-26-4956 (December 2026) instructs inventories to flag every elliptic curve outside P-384/P-521, which places
secp256k1 on the watch list today. And the November 30, 2026 Anthropic lattice papers, while purely theoretical
(galactic resource requirements, no reduction of ML-KEM/ML-DSA below their target security levels per
Cloudflare and PQShield analyses), removed any comfort that the lattice timeline is settled: the correct posture is
hybrid transition plus crypto-agility, not algorithm shopping.
Original claim Correction adopted by this spec
P-384 hard fork as the upgrade Rejected. P-384 is Shor-vulnerable and deprecated after 2030 under IR 8547. All consensus
crypto goes directly to ML-DSA-87 / ML-KEM-1024 via a hybrid transition.
P-384 is an immediate security boost CNSA 2.0 removes ECDH/ECDSA entirely from the approved set; P-384 is only a CNSA 1.0
interim fallback for TLS roots, never for consensus.
secp256k1 is fine until Q-day PP-26-4956 flags non-P-384/P-521 curves for inventory today; a joint NSA/CISA/ONCD
statement says no immediate widespread threat, but secp256k1's margin must be treated as
untrusted.
TLS: prioritize P-384 suites TLS 1.3 key agreement moves to RFC 10024 hybrid groups (X25519MLKEM768,
SecP384r1MLKEM1024).
fc: add p384 ECC backend fc gains a new PQ module and variant key/signature types; the blockers are the fixed 33-byte
public_key_data and 65-byte compact_signature, not curve choice.


## Page 4

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 3
Original claim Correction adopted by this spec
secp256k1-zkp: fork to p384-zkp No lattice-zkp path exists. Confidential operations are deprecated with a mandatory exit
window; secp256k1-zkp is frozen for historical replay only.
Scope: core + fc + TLS Expanded to bitshares-js (+ws), python-bitshares (+graphenelib), P2P transport, memos,
brainkey derivation, HTLC hashes, balance_claim, release signing, exchanges/custodians,
governance, fees and state bloat.
1.2 Deliverables in scope
Four repositories from github.com/bitshares are in scope for direct modification: bitshares-core (which vendors fc
and graphene as submodules/dependencies), bitshares-js (with bitsharesjs-ws), and python-bitshares (with
python-graphenelib). bitshares-ui is explicitly out of scope: it will be rebuilt from scratch against the JS and
Python deliverables defined here, so this spec defines the library-level contracts (Section 8) that any future UI
must consume. The secp256k1-zkp library is touched only to freeze and isolate it behind the
confidential-operations deprecation. Ecosystem parties (exchanges, custodians, Beet, DEXBot, hardware wallets)
are handled through published SDK contracts and a conformance test suite, not direct edits.
1.3 Reviewer-directed revisions incorporated
An independent review of the previous revision identified eight adjustments, all adopted. They are woven through
this document, and each is flagged at the point of application: (1) the hybrid transition's dual-maintenance cost is
budgeted and a hard legacy sunset date is set, with the legacy path frozen as a security-patched-only dependency
rather than a co-evolving one (Sections 4.3, 10); (2) the no-fork interim memo registry's key-substitution risk is
documented with explicit mitigations, including witness-quorum countersigning and out-of-band fingerprint
verification (Section 6.3); (3) the confidential-transactions deprecation carries a stakeholder and governance plan,
not just an engineering ticket (Section 7.3); (4) the hard fork is gated on client-library and exchange readiness, not
a calendar date (Section 10.2); (5) priorities are split into P0-Blocking and P0-Parallel so the critical path is
unambiguous (Section 2.3); (6) SLH-DSA is demoted from a recommended owner-tier default to an opt-in escape
hatch with a fee premium and an explicit non-CNSA warning (Section 5.2); (7) state-bloat economics are
computed and mitigated with engineering options rather than asserted as negligible (Section 7.4 and Appendix D);
(8) execution realism, given dormant JS/Python libraries and an EOL toolchain, drives the branch topology and the
readiness gates of the entire rollout plan (Sections 3, 10).
2. Guidance Baseline and Cryptographic Inventory
2.1 The guidance stack this spec obeys
BitShares is not a National Security System, and CNSA 2.0 is not a legal obligation for a public blockchain. It is
nevertheless the correct engineering benchmark, because it is the most conservative published target suite and
because institutional counterparties (exchanges, custodians, any .gov-adjacent integrator) will increasingly score
the chain against it. The table below is the authoritative baseline; where dates differ between sources, this spec
anchors to the earliest binding one.


## Page 5

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 4
Source Mandate / recommendation BitShares implication
CNSA 2.0 (CNSSP-15,
FAQ v2.2 Oct 2026)
AES-256; SHA-384/512; ML-KEM-1024 for key
establishment; ML-DSA-87 for signatures;
LMS/XMSS (SP 800-208) for software/firmware
signing only. No SLH-DSA, no HSS/XMSSMT, no
HashML-DSA, no FN-DSA planned. New NSS
acquisitions by Jan 1, 2027; phase-out by Dec 31,
2030; full QR by Dec 31, 2031.
Target end-state suite. ML-DSA-87 and
ML-KEM-1024 everywhere; LMS reserved for
release signing.
NIST IR 8547 final (Oct
27, 2026)
All quantum-vulnerable public-key algorithms
deprecated after 2030, disallowed after 2035.
Hybrid KEM validateable if at least one approved
component (SP 800-56C composite); hybrid
signatures accommodated but complex. TLS 1.3
with PQ KEX by Jan 2, 2030.
Sunset schedule for legacy secp256k1 in new
transactions: deprecate 2030, disallow 2035.
Hybrid transition is validation-friendly.
NSA PP-26-4956 (Dec
2026)
Six immediate actions: inventory; TLS 1.3 with
approved profiles (RFC 10024 hybrids); PQC
CAs/roots (RSA-3K or P-384 base interim);
replace certs/PKI/code-signing; update
software/firmware to enable PQC; triage
non-upgradable systems.
Operational checklist for Phase 0. Flags
secp256k1-class curves for inventory today.
FIPS 203 / 204 / 205 (Aug
2024); SP 800-227 final
(Sep 2025); SP 800-208
ML-KEM, ML-DSA, SLH-DSA parameter sets;
KEM combiner rules; stateful hash-based
signatures.
Algorithm specifications and the combiner
construction used for hybrid KEM.
HQC selected (Mar 2025),
FIPS 207 expected ~2027
Backup KEM on different mathematics. Crypto-agility slot only; no dependency before
FIPS 207 final.
RFC 10024 (Aug 2026) PQ/T hybrid TLS 1.3 groups:
X25519MLKEM768, SecP256r1MLKEM768,
SecP384r1MLKEM1024.
RPC / WebSocket / seed-node transport.
FIPS 140-3 CMVP (Dec
2026 status)
AWS-LC FIPS 3.1 validated with ML-KEM;
AWS-LC FIPS 4.0 adds ML-DSA (in process /
recently validated); OpenSSL 3.5 has native PQC
with FIPS provider validation pending.
Backend selection for node builds; AWS-LC for
FIPS-aligned builds, OpenSSL 3.5 as default,
liboqs for agility and testing only.
Two December-2026 events shaped the risk posture. First, the NSA advisory: its inventory action explicitly names
curves other than P-384/P-521, which includes secp256k1; the community reading (including Adam Back's
caution that the advisory's curve table dates to 2016 and names no new attack) argues against panic, and the joint
NSA/CISA/ONCD statement confirms no immediate widespread threat. This spec adopts the middle path:
prepare as if secp256k1's classical margin may be reduced by undisclosed advances, without treating a break as
established fact. Second, the Anthropic lattice papers of November 30, 2026: a quasi-polynomial quantum
algorithm for module-lattice problems whose resource requirements are, per Cloudflare's analysis and the authors'
own estimates, far beyond any realistic machine; deployed ML-KEM/ML-DSA remain at their target security
levels. Cloudflare nonetheless pulled its full-PQ target from 2029 to 2027, which this spec reads as the market
signal it is: hybrid now, agility forever.
2.2 Cryptographic inventory (CBOM seed)
Every row below is a real code path in the four repositories, verified against source. The build agent MUST
regenerate this as a machine-readable CycloneDX CBOM per repo in WP-X1 before any code changes, because
the inventory is the input to every later decision and because CISA's minimum elements for CBOM are expected
around March 2027.


## Page 6

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 5
Layer / asset Current crypto (verified in
source)
Risk Priority
Account authorities
(owner/active/memo)
public_key_type wraps
fc::ecc::public_key_data, a
33-byte compressed secp256k1
point, stored in cleartext on
chain.
Shor recovers the private key
from the public key. Unlike
P2PKH there is no hash shield:
every account, active or
dormant, is directly exposed.
P0-Blocking
Transaction signatures signature_type =
fc::ecc::compact_signature, 65
bytes with recovery id.
A CRQC forges any operation:
transfers, orders,
account_update, proposals,
withdrawals, HTLC, witness
feeds. In-flight replacement
inside the TaPoS window.
P0-Blocking
Block / witness signing Witness block_signing_key;
signed_block.witness_signature
(compact secp256k1).
Forged blocks, double-signing,
attacks on DPOS finality and
fork choice.
P0-Blocking
Encrypted memos memo_data with from/to public
keys, uint64 nonce, message
vector; ECIES secp256k1
ECDH to SHA-512 to
AES-256-CBC with a 4-byte
SHA-256 checksum
(graphenebase memo.py, fc
memo.hpp).
Harvest-now-decrypt-later is
already happening: every
historical memo is public
ciphertext. CBC plus checksum
is malleable, not AEAD. No
forward secrecy is possible on
chain.
P0-Blocking (SNDL)
Confidential / blinded
balances
secp256k1-zkp Pedersen
commitments and range proofs
(BSIP-0051: blind_transfer,
transfer_to/from_blind).
A CRQC breaks commitment
binding, enabling undetectable
inflation of blinded balances.
Range-proof soundness is
likewise discrete-log based.
P0-Blocking (deprecate)
P2P transport Ephemeral secp256k1 ECDH,
SHA-512 then SHA-256 key
derivation, city_hash_128 IV,
AES-256-CBC; handshake
unauthenticated.
SNDL of gossip and pending
transactions; active MITM
exists today; city_hash is not a
cryptographic KDF.
P1
HTLC hashlocks
(BSIP-44/64)
htlc_hash = static_variant of
ripemd160, sha1, sha256,
hash160.
SHA-1 is classically weak;
ripemd160/hash160 preimage is
160 bits, about 2^80 under
Grover, below the 128-bit floor.
Quantum preimage recovery
steals HTLC funds.
P1
Identifiers block_id_type,
transaction_id_type,
checksum_type are
fc::ripemd160; digest_type is
SHA-256; addresses are
ripemd160(sha512(pubkey))
with base58check.
RIPEMD-160 collision
resistance is roughly 2^80
classical and worse under
quantum collision search;
preimage 2^80 quantum.
Affects transaction/block id
integrity, TaPoS, address
checksums.
P1
balance_claim
(PTS/AGS/BTS 1.0)
Legacy secp256k1 and
address-based claims on
unclaimed genesis balances.
A CRQC (or classical break)
can forge claims on unclaimed
genesis balances forever unless
disabled.
P1


## Page 7

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 6
Layer / asset Current crypto (verified in
source)
Risk Priority
Brainkey / wallet files 16-word brainkey to SHA-256
to secp256k1; cli_wallet and UI
wallets encrypted with
weakly-derived password keys
(bitsharesjs enforces only a
12-character minimum); single
or few SHA passes.
Grover halves password search;
weak KDF makes guessing
cheap. Brainkey entropy itself
(~250 bits) is fine.
P1
TLS RPC / WebSocket Typically nginx-terminated TLS
1.2/1.3 with classical ECDHE
and RSA/ECDSA P-256
certificates.
SNDL of wallet queries;
quantum-vulnerable certificate
authentication.
P1
Release / supply chain Gitian reproducible builds,
SHA-256 checksums,
PGP-signed tags with some
expired keys.
Forged node or wallet binaries
are a mass key-theft path.
Long-lived trust roots.
P0-Parallel
JS crypto backend bitsharesjs uses ecurve/bigi pure
JavaScript (not constant-time),
bs58, crypto-js AES-CBC; last
meaningful commit January
2022.
Side channels, dormant
maintenance, no PQ capability.
P0-Blocking (revive)
Python backend python-bitshares re-exports
graphenebase; last release
v0.7.1 May 2022;
pyCryptodome AES-CBC.
Dormant; no PQ; malleable
memo encryption.
P0-Blocking (revive)
Node toolchain Core 7.0.4 (Oct 2026) Docker
image still Ubuntu 20.04;
supports Boost 1.58-1.74;
release notes state Ubuntu
22.04+ not supported for older
lines.
Ubuntu 20.04's OpenSSL 1.1.1
is EOL and cannot link modern
PQC libraries. This is the first
engineering blocker; nothing
else can proceed.
P0-Blocking (first)
2.3 Priority semantics
P0 means blocks all other work, not merely most severe. Under that discipline only three items are P0-Blocking:
the toolchain upgrade (nothing links without it), the SNDL memo path (data is being harvested today), and the
consensus signature path (the hard fork itself). Confidential-transaction deprecation is P0-Blocking for consensus
integrity but is sequenced with its own governance track. Release signing, the no-fork registry, CBOM production,
and client-library revival are P0-Parallel: urgent, but they can and must run concurrently on separate branches
without gating each other. Every work package in Sections 3 through 9 carries exactly one of these labels, and the
branch graph in Figure 2 has no edge from a P0-Parallel branch into the critical path.


## Page 8

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 7
3. Target Cryptographic Architecture
3.1 Algorithm selection
The end-state suite is CNSA 2.0-aligned with explicit agility slots. The transition state is hybrid in both directions:
classical plus post-quantum, verified where both legs exist, so that a break of either family does not strand the
chain. The agility slots are designated landing zones for future algorithms (HQC after FIPS 207, FN-DSA after
FIPS 206) that MUST NOT be depended upon before their standards are final.
Purpose Primary (end state) Transition (hybrid) Agility slot (do not depend
yet)
Account / transaction /
block signatures
ML-DSA-87 (FIPS 204) secp256k1 ECDSA plus
ML-DSA-87; verify BOTH legs
during transition
SLH-DSA-128s/256s (opt-in
escape hatch, non-CNSA, fee
premium); FN-DSA after FIPS
206 final
Memo, P2P and RPC key
establishment
ML-KEM-1024 (FIPS 203) secp256k1 ECDH (or X25519)
plus ML-KEM-1024 with an
HKDF-SHA-384 combiner per
SP 800-56C / SP 800-227
HQC after FIPS 207 final
(~2027)
Symmetric encryption AES-256-GCM (AEAD) Replaces AES-CBC plus
checksum everywhere
ChaCha20-Poly1305 optional
for constrained JS paths
(non-CNSA, document if used)
Hashing / KDF SHA-384 / SHA-512;
HKDF-SHA-384; Argon2id for
password KDF
SHA-256 retained only for
legacy consensus identifiers
SHA3-384/512 where CNSA
permits; not general purpose
Release / firmware signing LMS SHA-256/192 (SP
800-208) plus ML-DSA-87,
dual-signed
GPG retained during transition,
expired keys rotated out
HSS/XMSSMT NOT allowed
(CNSA); avoid
TLS 1.3 key exchange RFC 10024 groups:
X25519MLKEM768 (compat)
and SecP384r1MLKEM1024
(.gov-aligned)
Classical P-384 ECDSA
certificates as interim, hybrid
KEX now
ML-DSA / composite
certificates when CA/Browser
Forum and Merkle Tree
Certificate ecosystems mature
HashML-DSA is disallowed by CNSA 2.0 and MUST NOT be used: sign the canonical serialized transaction bytes
directly with ML-DSA-87 under a domain-separation context string (for example the ASCII bytes of BTS-TX-v1
concatenated with chain_id). Stateful LMS/XMSS MUST NOT ever be used for account keys; state reuse in a
signing context with unlimited signing operations is catastrophic, and the SP 800-208 restriction to
software/firmware signing exists for exactly that reason. LMS is used only for release signing where key state lives
in an HSM-backed, one-time-use counter regime.
3.2 Key and signature representation (the real fc work)
The central data-structure change is replacing the fixed-size secp256k1 types with versioned variable-type
wrappers. This is where most implementation bugs will live, so the representation is specified precisely.


## Page 9

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 8
S-1 Variant key type
public_key_type becomes fc::static_variant. Variant tags are stable forever: 0 = legacy secp256k1 (33 B), 1 = ML-DSA-87
(2592 B), 2 = ML-DSA-65 (1952 B, non-CNSA cost tier), 3 = SLH-DSA (32/64 B key), 4 = SHA-256 key commitment (32
B, Section 7.4). FC_REFLECT descriptors, JSON encoders, and base58 encoders are regenerated for each variant. New
address prefixes (BTSMLD for ML-DSA, BTSKEM for ML-KEM encapsulation keys) with a SHA-384-truncated checksum
replace RIPEMD-160 checksums for all new key encodings.
S-2 Variant signature type
signature_type becomes fc::static_variant. ML-DSA has no public-key recovery: every verification path MUST resolve the
public key from the account authority rather than recovering it from the signature. The affected API surface:
get_potential_signatures, get_required_signatures, get_key_references, signature ordering and deduplication rules, and
verify_authority.
S-3 Transactions and blocks
signed_transaction and signed_block carry a vector. The wire/JSON format gains a version field. Peers negotiate capability in
the hello handshake using the reserved graphene message-id range 5000-5099 (unknown message types in this range are
already ignored by old nodes, which gives graceful upgrade). Chainbase object schema changes force a database version bump
and a full replay; BitShares core hard forks already require replay (the 7.0.0 release notes measured a few hours), and
PQ-signed checkpoints/snapshots MUST be published to bound new-node sync time.
S-4 Identifiers
RIPEMD-160 transaction and block ids are retained for legacy compatibility, but the PQ path additionally signs and
references a SHA-384 (or SHA-384-truncated-to-256) digest. A hard-fork option moves new-era ids to SHA-256/SHA-384
with a documented migration (Appendix C). Every remaining fc::sha1, sha224 and ripemd160 use is audited; SHA-1 leaves
all consensus-facing paths.
3.3 Authorities and migration mechanics
Migration is an ordinary account operation, not a special regime: an account_update replaces owner/active/memo
keys with PQ variants. To reduce cost and coordination, a new atomic operation account_migrate_pq updates all
three authorities plus the memo key in one transaction, is submittable as a proposal for multisig accounts, and is
the single operation the migration wizard and CLI expose. Weights and thresholds are unchanged; mixed
classical/PQ authorities are valid during the transition so a 3-of-5 multisig can rotate members one account_update
at a time.
Brainkey-compatible derivation is the single most important UX decision in this plan. FIPS 204 key generation is
deterministic from a 32-byte seed and FIPS 203 from a 64-byte seed, so PQ keys can be derived from the existing
16-word brainkey via HKDF-SHA-384(brainkey, BTS-PQ-v1 || account_index || role) for role in {owner, active,
memo}. Users keep the same backup phrase they already have; wallets derive, not re-back-up. This kills the
lost-key failure mode that dooms most migration campaigns: any user who can restore their wallet today can
migrate tomorrow.


## Page 10

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 9
PQ seed derivation (normative pseudocode, all repos implement identically)
role_info = 'BTS-PQ-v1' || varuint(account_index) || role # role: 'owner'|'active'|'memo'
mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=32)
mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed) # deterministic (FIPS 204)
mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=64)
(ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed) # dk only for memo keys
The exact bytewise construction, test vectors, and cross-repo golden fixtures are specified in BSIP-138 (Appendix C); the four
implementations MUST produce identical derived keys from identical brainkeys, verified by the x/interop-matrix CI job.
3.4 Signature semantics during transition
During the hybrid window a transaction from a migrated account carries a hybrid signature and both legs are
verified; a transaction from an unmigrated account carries a legacy signature and is accepted until sunset T. After
T, legacy-only signatures on new transactions are rejected (historical blocks still verify against libsecp256k1
forever, or against PQ-signed checkpoints). The legacy verification stack is frozen: libsecp256k1 and the fc
secp256k1 backend receive security patches only, no feature work, and are expected to be removable from
new-node binaries entirely once PQ-signed checkpoints cover the pre-T chain. This freeze is the reviewer's
dual-maintenance point made binding: the hybrid window has a cost proportional to its length, so its length is
capped by governance (Section 10), not by inertia.
4. Economics, Fees and State
4.1 Computed size and growth figures
All figures in this section are computed from FIPS 203/204 parameter sizes by the companion script (Appendix
D) and are reproduced exactly; the build agent MUST NOT re-derive them by hand. ML-DSA-87 public keys are
about 78x larger than secp256k1 keys and signatures about 71x; that is a storage and bandwidth problem, not a
CPU problem (native ML-DSA verification is comparable to or faster than ECDSA verification).


## Page 11

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 10
Figure 1: Legacy, pure-PQ and hybrid object sizes (bytes, log scale). Hybrid adds only 65 bytes over pure PQ on signatures; the real
growth driver is the PQ component itself.
Metric Legacy PQ (ML-DSA-87 /
ML-KEM-1024)
Hybrid
Public key per authority key 33 B 2,592 B (x78.5) 2,592 B
Signature per signer 65 B 4,627 B (x71.2) 4,692 B (+1.4%)
Per-account key state
(owner+active+memo)
99 B 7,776 B (x79) same
State for 1M / 2M accounts 99 / 198 MB 7.78 / 15.55 GB same
State, hash-committed option 99 B/acct 96 B/acct commitment n/a
Single-sig transfer tx 265 B 4,827 B (x18.2) 4,892 B (x18.5)
2-of-3 multisig tx 330 B 9,454 B (x28.6) 9,519 B
Throughput, 2 MB / 3 s blocks
(ceiling)
2,638 tx/s 145 tx/s 143 tx/s
Chain growth at 10 tx/s 0.08 TB/yr 1.52 TB/yr 1.54 TB/yr
Memo (80 B payload) 158 B 1,677 B (x10.6) 1,743 B
Fee units (price_per_kbyte) 1 KB-unit 5 KB-units 5 KB-units
Block signature 65 B 4,627 B (+131 MB/day at
28,800 blocks)
4,692 B
4.2 Fee and limit policy
The fee schedule already charges per serialized KBYTE, so a PQ transfer pays roughly 5x the data fee of a legacy
transfer with unchanged base operation fees. Two opposing incentives must be balanced: PQ transactions should
not be priced as luxury goods (that stalls migration), but underpricing 4.8 KB transactions invites block-space
exhaustion. The BSIP-142 fee package therefore: (a) introduces a PQ signature data fee distinct from operation
data fees, calibrated so a single-sig PQ transfer costs at most 2x a legacy transfer during the migration incentive


## Page 12

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 11
window and converges to cost-based pricing after sunset; (b) raises maximum_transaction_size to accommodate
multisig PQ transactions (a 10-of-15 PQ authority needs ~50 KB before other fields); (c) raises
maximum_block_size conservatively with a bandwidth DoS analysis; (d) adds a per-block signature-bytes budget
so a block full of PQ transactions cannot displace operation throughput entirely; and (e) publishes witness
RAM/shared_memory sizing guidance. A migration-period fee rebate (refund of the PQ data fee for
account_migrate_pq and the first N PQ transfers) is offered as a governance option.
4.3 State bloat mitigations (engineer's menu)
Full PQ keys in authorities cost 7.78 GB per million accounts versus 99 MB today. That is survivable for witness
nodes but hostile to explorers, mirrors and light clients. Three mitigations are specified; the default
recommendation is (a) with (b) opt-in, and (c) is an escape hatch with a fee premium.
1. Default - full keys in authority: simplest verification (no reveal race), highest state cost. Recommended
default for active authorities; 7.78 GB per 1M accounts is within witness hardware norms (the chainbase
object is stored once per account, not per transaction).
2. Opt-in - hash-committed authorities: the authority stores a 32-byte SHA-256 commitment to the PQ public
key; the full key is revealed in the spending transaction. State drops to 96 MB per 1M accounts, at the cost of
+2.6 KB per spend and a reveal-window design (the revealed key must be checked against the commitment,
and key rotation invalidates outstanding reveals). Offered as an account option, not the default, precisely
because reveal races are a new class of bug.
3. Escape hatch - SLH-DSA-256s for cold owner keys: 64-byte keys slash state, but 29,792-byte signatures
mean any owner-authority action, including the very account_migrate_pq that installs it, carries ~30 KB of
signature (6.4x the ML-DSA-87 signature). Non-CNSA. Demoted per review to opt-in with a UI fee warning;
not a recommended default for any tier.
A fourth lever is ML-DSA-65 for cost-sensitive active keys (1952-byte keys, 3309-byte signatures, NIST category
3, non-CNSA). It is a valid personal trade-off and remains in the variant registry, but the chain default and all
documentation examples use ML-DSA-87 so that the ecosystem converges on one primary algorithm.
5. Data Confidentiality: Memos and SNDL
5.1 The threat, stated precisely
Every memo ever sent on BitShares is ciphertext on a public chain, encrypted to a public key that a CRQC can
derive from chain data alone. Harvest-now-decrypt-later is not a future risk; it is a present-tense fact about
historical data. No migration can protect those bytes retroactively. What the migration controls is the exposure
window of new data, and that is why the memo path is P0-Blocking and has a no-fork interim measure that ships
before any hard fork.


## Page 13

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 12
5.2 Target memo format (post hard fork)
S-5 PQ memo_data variant
A new memo variant carries: version byte; sender's ephemeral ML-KEM-1024 encapsulation key (1568 B, only when the
sender key is not already published); ML-KEM-1024 ciphertext (1568 B) encapsulated to the recipient's published PQ memo
key; 12-byte AES-GCM nonce; ciphertext plus 16-byte tag over the memo payload. Shared secret =
HKDF-SHA-384(ss_classical || ss_pq, info = context binding both public keys and both ciphertexts) during the hybrid
window; pure ss_pq after sunset. Total ~1,677 B for an 80-byte payload versus 158 B today.
The hybrid combiner is required during transition per SP 800-56C and SP 800-227: the classical leg (a fresh
ephemeral ECDH) means a memo sent during the hybrid window remains confidential even if lattices fall, and the
PQ leg means it remains confidential even if ECC falls. The context/info string MUST bind both public keys and
both ciphertexts to prevent key-unknown-key-share and re-encapsulation attacks; the exact byte layout is
normative in BSIP-139.
5.3 No-fork interim: the PQ1 memo format and key registry
Waiting 18 months for a hard fork while new memos leak is unacceptable, so an interim format rides inside the
existing memo.message byte field: a magic prefix PQ1 followed by the versioned PQ payload from S-5. Recipient
PQ memo keys are discovered from a registry of custom_operation entries published by each account and signed
by that account's active key. Legacy wallets see an opaque binary memo; upgraded wallets detect the magic and
decrypt. This ships in the JS and Python libraries months before the fork and immediately closes the new-data
SNDL window for opted-in users.
Trust model of the interim registry (reviewer point 2, made explicit)
Registry authenticity rests on pre-Q-day secp256k1 signatures. That is exactly the algorithm the migration is escaping: an
adversary who can forge secp256k1 signatures can inject a malicious PQ key into the registry and redirect new memos.
The interim format therefore MUST be documented as reducing SNDL exposure, not as eliminating key-substitution
risk. Binding mitigations, all specified in WP-C8: (1) the registry entry binds the PQ key to the account id and a
user-chosen fingerprint, displayed by wallets for out-of-band verification by high-value counterparties; (2) a
witness-quorum countersignature option, where a committee of reputable witnesses co-signs registry entries, is provided
for institutional users; (3) the registry is pruned and re-attested at the hard fork, when entries are re-signed with the
account's new PQ authority; (4) the whole interim mechanism is retired at sunset T along with legacy signatures.
Historical memos get an honest advisory, not a fake fix: the release notes, wallet UI and documentation MUST
state that all pre-migration memos should be considered eventually public, and sensitive coordination should move
to forward-secret PQ channels (for example Signal's PQXDH) rather than on-chain memos. The advisory text is a
deliverable of WP-X1.


## Page 14

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 13
6. Consensus-Integrity Deprecations
6.1 Confidential transactions: engineering verdict
Pedersen commitments and range proofs are discrete-log constructs. A CRQC breaks commitment binding, which
means an attacker could open a blinded balance to an arbitrary value: undetectable inflation. There is no
production-grade standardized lattice-based replacement (NIST's PQC scope excludes zero-knowledge range
proofs), and no credible p384-zkp fork (the original draft's idea) exists or is coming. The only sound engineering
choice is deprecation: hard-fork disable of new blind/CA operations, a mandatory unblinding exit window to
transparent PQ accounts, then code-path removal. secp256k1-zkp itself is frozen for historical replay only.
6.2 The governance fight, planned for (reviewer point 3)
Blind transfers are a privacy feature with a committed user base, and treating their removal as a routine BSIP
invites an organized blocking campaign that stalls the whole PQ package. The plan therefore separates the
deprecation into its own BSIP (BSIP-141) with its own vote, and pairs it with a stakeholder program: (1) a
published political risk assessment naming the stakeholder groups (privacy-focused users, mixing-service
operators, exchanges that list blinded assets) and their minimum acceptable exit window; (2) an exit window of no
less than 12 months from vote to disable, with clear on-chain notice and wallet messaging, so no user is surprised;
(3) an honest privacy trade-off statement: transparent accounts with PQ keys are weaker for linkability analysis,
and the compensating privacy measures available on the transparent side (one-time recipient addresses derived
per-transfer, Chaumian-style mixing services built on ordinary transfers) are documented as ecosystem follow-ups
rather than core deliverables; (4) a research watcher clause: if a standardized lattice commitment / range-proof
scheme reaches maturity, a future BSIP may reintroduce confidential operations on PQ foundations. What is NOT
offered is a rushed timeline or a pretense that the privacy loss is trivial.
6.3 HTLC and balance_claim
The HTLC hashlock static_variant keeps sha256 and adds sha384; sha1, ripemd160 and hash160 are rejected for
new HTLCs at the hard fork (SHA-256 preimage resistance under Grover is 2^128, which meets the floor;
RIPEMD-160's 2^80 does not). Existing weak-hash HTLCs are migrated or expired by their own timeouts, with a
published advisory to claimants. balance_claim is sunset on a governance-chosen date: unclaimed genesis balances
are otherwise a permanently quantum-forgeable fund pool. The sunset is announced years ahead, at minimum 24
months, consistent with how the PTS/AGS claims were historically communicated.


## Page 15

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 14
7. Transport, Wallets and Side Channels
7.1 P2P network protocol
The current graphene P2P handshake is ephemeral secp256k1 ECDH deriving an AES-256-CBC key with a
city_hash_128 IV, and it is unauthenticated: a network-level adversary can MITM gossip today. The replacement
is a Noise-pattern handshake with a hybrid KEM: each node generates an ML-DSA-87 identity key (node_id) plus
an ephemeral X25519 share; key material is ML-KEM-1024 encapsulation to the peer's static PQ key combined
with the X25519 exchange through HKDF-SHA-384; the record layer is AES-256-GCM with sequence-number
nonces; both sides authenticate via ML-DSA signatures over the transcript, giving downgrade protection; the
connection rekeys on volume/timeout limits. Negotiation uses the 5000-5099 message-id range so pre-PQ nodes
ignore the extensions and keep gossiping until the fork. This closes both SNDL of pending transactions and the
existing active MITM.
7.2 Wallet files, RNG and key derivation
Wallet file format v2 across cli_wallet, bitsharesjs (IndexedDB) and python-bitshares: AES-256-GCM with
Argon2id password KDF (memory-hard parameters: at least 64 MiB, t=3, p=1, tuned for ~0.5 s on target
hardware), versioned header, legacy-format import path. The current weak KDF (single/few SHA passes,
12-character minimum in the JS wallet) is a Grover-discounted brute-force hole and is removed. RNG: SP
800-90A DRBG via OpenSSL/AWS-LC in native code, crypto.getRandomValues in browsers, secrets in Python;
ML-DSA signing uses hedged randomness by default (FIPS 204 permits randomized signing with a fresh
randomizer per signature, which avoids the deterministic-nonce correlation risks that broke some
ML-DSA-embedded implementations); seeds and nonces are never reused across roles or algorithms.
7.3 Side channels and the JavaScript backend question
All native signing paths use constant-time implementations: OpenSSL 3.5 or AWS-LC (AVX2) for the node,
cli_wallet and high-value Python paths. The JavaScript situation is harder. @noble/post-quantum is the only
maintained pure-JS PQ library, and it is self-audited (April 2026), not independently audited, and explicitly not
constant-time. The policy set by this spec: pure-JS @noble/post-quantum is acceptable for signature
VERIFICATION and for low-value hot wallets with the caveat displayed; high-value browser signing MUST use a
WASM build of liboqs (or AWS-LC via WASM) or delegate signing to a native companion. An independent audit
(Cure53, NCC Group or Trail of Bits class) of the JS PQ path is a release gate for bitshares-js 3.x stable, budgeted
in the worker proposal. The Python path avoids the question by using pyca/cryptography, whose
AWS-LC/BoringSSL backend ships constant-time ML-KEM and ML-DSA with no pure-Python fallback on any
signing path.


## Page 16

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 15
8. Transport Security and Supply Chain
8.1 TLS / RPC / WebSocket (NSA PP-26-4956 steps 2-3)
All node RPC, WebSocket, seed-node, faucet and explorer endpoints move to TLS 1.3 only, terminated by
OpenSSL 3.5 / AWS-LC s2n-tls / nginx builds that negotiate RFC 10024 hybrid groups: X25519MLKEM768
(already negotiated by major browsers) as the default and SecP384r1MLKEM1024 for .gov-aligned clients. TLS
1.0/1.1 and non-PQ groups are disabled. Public Web-PKI ML-DSA certificates are not yet generally available (the
pure ML-DSA TLS draft is on hold at the IESG as of late November 2026, and Let's Encrypt is targeting Merkle
Tree Certificates with ML-DSA for early February 2027), so the interim certificate posture is: classical P-384
ECDSA certificates from the existing Web PKI (the CNSA 1.0 interim base NSA step 3 endorses) with hybrid
KEX for confidentiality now; ML-DSA or composite ML-DSA certificates pinned for private/known-party RPC
endpoints immediately; migration to MTC profiles when Let's Encrypt makes them generally available, which is a
configuration change, not a code change, by design.
8.2 Release signing and supply chain (NSA step 4)
Node and wallet binaries, Docker images and source tags are dual-signed with LMS SHA-256/192 (SP 800-208,
HSM-backed one-time key state) plus ML-DSA-87. Expired GPG keys are rotated out of the release process and
the key-transition document is published. Gitian reproducible builds are retained and extended to produce the PQ
signatures reproducibly. Every release publishes an SBOM plus the repo CBOM (CycloneDX with the
cryptographic components enumerated). npm packages ship provenance attestations; Python packages ship PyPI
attestations via trusted publishing. Vendor PQC readiness is assessed against the published ASD/CISA/NSA
vendor questions and recorded in the CBOM notes.
8.3 FIPS posture
For FIPS-aligned builds the backend is AWS-LC (its FIPS 3.1 module is CMVP-validated with ML-KEM; the 4.x
line adds ML-DSA and carries recent validations / completions in the CMVP queue as of December 2026),
exercised against ACVP vectors in CI. OpenSSL 3.5 is the default backend for general builds (native
ML-KEM/ML-DSA/SLH-DSA with hybrid PQ key exchange as the TLS default) with its FIPS provider status
tracked. liboqs is wired behind a CMake flag for agility and interop testing only, never shipped as a production
validation claim.


## Page 17

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 16
9. Work Packages, Branches and Commit Series
9.1 Branch topology and integration rules
The program is decomposed so that every unit of work is a feature branch with a single purpose, an owner repo,
and acceptance tests; branches stack so each merge is individually reviewable and revertible. The trunk for the
C++ stack is bitshares-core main; the JS work proceeds on a bitshares/pqc fork until revival is proven, then lands
upstream; the Python work likewise on bitshares/pqc-py. The critical path is core/pq0 to pq3 to release/7.1.x-PQ;
everything else merges around it. Two rules are absolute: no branch mixes repos, and no branch merges with a
failing acceptance test.
Figure 2: Branch topology across the three repos plus cross-repo tracks. Solid arrows are merge dependencies; dashed arrows are soft
dependencies (serialization contracts, interop tests, coordination). P0-Blocking labels mark the critical path. Detailed per-branch specs are
the tables of Sections 9.2-9.5.


## Page 18

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 17
9.2 bitshares-core / fc / graphene work packages
fc and graphene changes land inside the bitshares-core repository (and its submodule trees) because that is where
the vendored copies live and where the release train runs. Each work package below is one branch; the commit
bullets inside are the expected commit series (agent: one logical change per commit, conventional-commit
messages, each commit compiling and passing the test suite).
WP-C0 core/pq0-toolchain [P0-Blocking, weeks 1-2]
The unblocking branch. No cryptographic content. Commits: (1) Docker/CI base to Ubuntu 24.04, add 26.04 to the CI matrix;
(2) compiler baseline to C++20; (3) Boost floor to 1.83 (supported range becomes 1.83+); (4) CMake floor 3.16 with policy
settings; (5) introduce FC_PQ_IMPL CMake switch (openssl | aws-lc | liboqs) defaulting to openssl, with find-module stubs
for each backend; (6) link OpenSSL 3.5 and AWS-LC in CI matrix builds, liboqs behind the flag; (7) update build docs and
Gitian descriptors. AX-0: full test suite green on Ubuntu 24.04 with OpenSSL 3.5 and AWS-LC; a hello-world PQ signature
and encapsulation round-trips through each backend.
WP-C1 core/pq1-fc-crypto [P0-Blocking, weeks 2-3]
The cryptographic core of the program. Commits: (1) fc/crypto/mldsa.hpp + impl with keygen/sign/verify and hedged
signing; (2) fc/crypto/mlkem.hpp with encaps/decaps; (3) fc/crypto/slhdsa.hpp (128s and 256s; exposed only via the agility
registry); (4) fc/crypto/hybrid.hpp implementing the SP 800-56C combiner: HKDF-SHA-384 over concatenated shared
secrets with the context binding; (5) AES-256-GCM wrapper deprecating the CBC+checksum helpers; (6) Argon2id KDF
wrapper; (7) value types mldsa87_public_key (2592 B), mldsa_signature (4627 B), slhdsa types, hybrid_signature (4692 B),
with FC_REFLECT, JSON and base58 encodings with new prefixes BTSMLD/BTSKEM and SHA-384-truncated
checksums; (8) bech32m encoder for future address formats; (9) NIST ACVP KAT vectors wired into the test suite for
ML-DSA-87, ML-KEM-1024, SLH-DSA; (10) Wycheproof-style edge vectors for the combiner and GCM usage. AX-1: all
KATs pass on all three backends; constant-time spot checks (dudect) on native paths; interop fixtures exported for the
x/interop-matrix job.
WP-C2 core/pq2-protocol [P0-Blocking, weeks 4-5]
Protocol-layer adoption of the variant types. Commits: (1) public_key_type and signature_type become static_variants with
stable tags (S-1/S-2); (2) authority verification walks any variant mix; (3) account_update accepts PQ key variants; (4) new
account_migrate_pq operation (atomic owner+active+memo update, proposal-compatible); (5) HTLC hash variant set
updated (drop sha1/ripemd160/hash160 for new contracts, add sha384) behind the fork gate; (6) serialization/JSON
round-trip tests for every operation carrying keys or signatures; (7) get_potential_signatures / get_required_signatures /
get_key_references updated for non-recoverable signatures. AX-2: golden serialization fixtures (shared with JS/Python)
round-trip; a mixed-authority account (legacy owner, PQ active) signs and verifies end-to-end on a private test chain.
WP-C3 core/pq3-consensus [P0-Blocking, weeks 6-8]
The hard fork itself. Commits: (1) HARDFORK_BTS_PQ_1_TIME gate constant and config; (2) PQ memo variant (S-5) in
transfer and all memo-carrying operations; (3) PQ block/witness signing: witness block_signing_key accepts ML-DSA-87,
signed_block carries the variant signature; (4) fee schedule parameters: PQ signature data fee, maximum_transaction_size
raise, per-block signature-byte budget (BSIP-142 numbers); (5) chainbase schema version bump with migration/replay path;
(6) PQ-signed checkpoint/snapshot generation and validation; (7) fork-gated sunset guard: configurable rejection of
legacy-only signatures at time T, disabled by default, enabled by governance; (8) full replay of mainnet historical blocks in CI
(nightly job). AX-3: replay of a mainnet snapshot block range succeeds; testnet hard-fork rehearsal passes; sunset guard drill
executes on testnet.


## Page 19

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 18
WP-C4 core/pq4-net-p2p [P1, weeks 5-7]
Commits: (1) message-id allocation in the 5000-5099 range for PQ handshake and negotiation; (2) hybrid-KEM authenticated
handshake per Section 7.1 with ML-DSA-87 node identities; (3) AES-GCM record layer with rekey; (4) downgrade
protection (transcript-signed negotiation); (5) old-node compatibility verified (pre-PQ nodes stay in gossip until fork); (6)
fuzz the handshake parser. AX-4: mixed-version mesh of 20 nodes runs 24 h without desync; man-in-the-middle injection
attempt fails closed; handshake fuzzing 1M iterations clean.
WP-C5 core/pq5-deprecations [P0-Parallel, weeks 6-10]
Commits: (1) fork-gated rejection of new blind/CA operations (BSIP-141); (2) exit-window helpers: unblind-to-PQ-account
operation path with documentation; (3) balance_claim sunset gate (BSIP-143 date); (4) weak-hash HTLC rejection gate; (5)
user-facing advisory strings; (6) secp256k1-zkp subtree frozen: last commit message documents the freeze, CI keeps
compiling it for replay only. AX-5: post-gate testnet rejects new blind ops and weak-hash HTLCs; unblind path exercised by
test vectors; replay of historical blind ops still validates.
WP-C6 core/pq6-api-plugins [P1, weeks 7-9]
Commits: (1) database API: variant-aware key queries, account_by_address for PQ key hashes; (2) account_history /
elasticsearch plugin schema for variable-length signatures and PQ keys; (3) snapshot plugin emits PQ-signed snapshots; (4)
custom_operations / registry indexing for WP-C8 consumption; (5) API JSON schema docs regenerated. AX-6:
explorer-shaped queries return correct data for PQ accounts on a migrated testnet; elasticsearch reindex of a migrated chain
segment completes and spot-checks.
WP-C7 core/pq7-release [P0-Parallel, weeks 8+]
Commits: (1) LMS key/state management tooling (HSM-backed); (2) release signing pipeline: dual LMS + ML-DSA-87 over
binaries and Docker manifests; (3) Gitian descriptor updates; (4) SBOM/CBOM generation into the release artifact; (5) GPG
key rotation and transition doc. AX-7: a verifier script checks dual signatures on a produced release end-to-end; reproducible
build of the PQ release matches across two environments.
WP-C8 core/pq8-registry [P0-Parallel, weeks 2-4, ships before the HF]
The no-fork interim (Section 5.3). Commits: (1) custom_operation registry entry format specification (BSIP-140): account,
PQ memo key, fingerprint, optional witness-quorum countersignatures; (2) indexer exposing registry lookups via API; (3)
PQ1 memo format constants and validation helpers (consensus-neutral); (4) testnet deployment of registry entries by
early-migrating accounts. AX-8: a JS wallet and a Python wallet both resolve the same account's registry entry and exchange a
PQ1 memo on current mainnet rules with no fork.
9.3 bitshares-js work packages (fork bitshares/pqc)
WP-J0 js/pq0-modernize [P0-Blocking, weeks 1-2]
Revival before features. Commits: (1) CI on Node 20/22 with lint and test gates; (2) dependency audit and pinning, remove
dead deps; (3) replace ecurve/bigi with @noble/secp256k1 for legacy paths (constant-time, maintained); (4) npm provenance
setup; (5) TypeScript type surface for public API. AX-J0: full existing test suite green on modernized stack; bundle-size
budget enforced in CI.


## Page 20

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 19
WP-J1 js/pq1-serialize [P0-Blocking, weeks 3-4]
Commits: (1) variant key/signature types mirroring S-1/S-2 with varbytes serialization; (2) base58 encoders with
BTSMLD/BTSKEM prefixes and SHA-384-truncated checksums; (3) TransactionBuilder paths for variant signatures and
account_migrate_pq; (4) golden fixture tests against core-generated vectors. AX-J1: byte-identical serialization to core
fixtures for 100 percent of cases.
WP-J2 js/pq2-crypto [P0-Blocking, weeks 4-6]
Commits: (1) @noble/post-quantum integration for ML-DSA-87 verify and ML-KEM-1024 encaps (verification-tier usage
per policy); (2) WASM liboqs signing backend with fallback policy wiring; (3) hybrid memo encode/decode per S-5; (4) PQ1
interim format; (5) brainkey PQ derivation per Section 3.3. AX-J2: KATs pass; a PQ memo round-trips with the Python
implementation; signing-path policy blocks noble on high-value tiers unless explicitly overridden.
WP-J3 js/pq3-registry-client [P0-Parallel, weeks 4-6]
Commits: (1) registry read/write against WP-C8 API; (2) fingerprint display for out-of-band verification; (3) wallet v2:
AES-256-GCM + Argon2id over IndexedDB; (4) legacy wallet import. AX-J3: registry round-trip on testnet; wallet v2
upgrade path from v1 fixtures; Argon2id parameters enforce the documented floor.
WP-J4 js/pq4-ws-tls and pqc-ui-kit [P1, weeks 6-8]
Commits: (1) bitsharesjs-ws: tolerate/require RFC 10024 groups, PQ node feature negotiation; (2) publish
@bitshares/pqc-ui-kit: headless React/Preact components (key-type badges, migration wizard flow, PQ memo composer, fee
estimator, sunset countdown) for the future UI rebuild; (3) component tests. AX-J4: ui-kit components render against fixture
API responses; ws library connects to an RFC 10024 endpoint.
WP-J5 js/release/3.x-PQ [ship gate]
v3.0.0 major: all WP-J0..J4 merged, audit complete (Section 7.3 gate), provenance attestations, migration guide,
semver-major changelog. AX-J5: independent audit findings resolved or formally accepted; interop matrix green.
9.4 python-bitshares work packages (fork bitshares/pqc-py)
WP-P0 py/pq0-graphenelib [P0-Blocking, weeks 2-4]
Commits: (1) pyca/cryptography backend (>= 46; ML-KEM/ML-DSA via its AWS-LC-based releases) behind a backend
interface; (2) optional liboqs-python backend for testing; (3) hybrid KEM + AES-GCM memo replacing graphenebase
ECIES; (4) Argon2id wallet KDF; (5) ACVP vectors in tests; (6) PQ brainkey derivation. AX-P0: KATs pass; memo interop
with JS and core fixtures.
WP-P1 py/pq1-bitshares [P0-Blocking, weeks 4-6]
Commits: (1) variant serialization matching core fixtures; (2) TransactionBuilder PQ paths and account_migrate_pq; (3)
wallet v2 with import; (4) uptick CLI: migrate, pq-memo, registry commands; (5) docs. AX-P1: CLI drives a full migration
and PQ transfer on testnet.


## Page 21

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 20
WP-P2 py/pq2-registry [P0-Parallel, weeks 5-7]
Commits: (1) registry client; (2) cross-interop tests with JS (shared vector corpus); (3) DEXBot/Beet coordination stubs and
adapters. AX-P2: JS/Python PQ1 memo exchange passes both directions.
WP-P3 py/pq3-exchange-sdk [P1, weeks 7-10]
Commits: (1) custodian reference implementation: PQ custody keys, HSM signing guide; (2) deposit/withdraw parsers for
variant signatures and PQ memos; (3) exchange conformance test-suite runner. AX-P3: conformance suite passes against a
reference exchange sandbox.
WP-P4 py/release/0.8-PQ [ship gate]
v0.8.0: merged WP-P0..P3, PyPI trusted publishing with attestations, migration guide. AX-P4: audit of the Python PQ path
closed; interop matrix green.
9.5 Cross-repo tracks
WP-X1 x/cbom-inventory [P0-Parallel, week 1]
CycloneDX CBOM per repository enumerating every cryptographic asset from Section 2.2, plus the PP-26-4956 six-action
checklist applied to BitShares infrastructure, plus the SNDL advisory text. Deliverable: CBOMs committed to each repo,
published on the docs site.
WP-X2 x/bsips [governance, weeks 1-6 drafting]
The BSIP-137..144 package (Appendix C): key/sig variant types; authorities and account_migrate_pq; PQ memos; PQ
block/witness signing; P2P; confidential-ops deprecation; fee/limit package; sunset and freeze policy; identifier hash
migration option; registry format. Each BSIP carries its test vectors and the acceptance criteria from this spec.
WP-X3 x/interop-matrix [quality, weeks 3+]
CI job running shared vectors across OpenSSL, AWS-LC, liboqs, noble, pyca and BouncyCastle implementations of every
construction this spec defines (signature, KEM combiner, memo format, derivation, serialization). Any implementation drift
blocks all ship gates.
WP-X4 x/testnet-rehearsal [ship gate, weeks 9-10]
Public testnet hard-fork rehearsal of BTS-PQ-1: witness drill (key rotation to PQ signing keys), emergency sunset-guard
exercise, replay benchmark, exchange sandbox window. Success criteria: 90 percent of active witnesses participating, no
unresolved consensus failures, replay within 2x of the legacy baseline.


## Page 22

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 21
10. Rollout Plan and Governance
10.1 Phases mapped to the guidance calendar
The calendar anchors to the binding external dates: NIST IR 8547 deprecation of quantum-vulnerable public-key
crypto after 2030 and disallowance after 2035; CNSA 2.0 new-acquisition alignment from January 1, 2027 and
full quantum-resistance by December 31, 2031; and the EO 14412 / OMB M-26-15 federal milestones (PQ key
establishment by end-2030, signatures by end-2031) that institutional counterparties will impose on the chain de
facto. BitShares' own dates are set ahead of these where the chain's slower coordination demands it: the sunset
vote lands in 2029 so enforcement can be 2030.
Figure 3: Program phases against the guidance calendar. Dashed red lines mark binding external dates: CNSA 2.0 new acquisitions (Jan
2027), IR 8547 deprecation (after 2030), CNSA full QR / EO signatures (Dec 2031), IR 8547 disallowance (after 2035).
Phase Window Exit criteria (all required)
P0 Inventory and quick
wins
Dec 2026 - Q1 2027 CBOMs published (WP-X1); TLS 1.3 + RFC 10024
hybrid live on all RPC/WS/seed endpoints with
P-384 interim certs; PQ release signing (WP-C7 first
cut); PQ1 registry live with JS/Python client support
(WP-C8/J3/P2); SNDL advisory published.
P1 Foundations 2027 WP-C0/C1 merged (toolchain + fc PQ); wallet v2 in
all clients; brainkey PQ derivation frozen in
BSIP-138 with golden vectors; audits commissioned;
CNSA 2.0 new-acquisition alignment demonstrated
for node infrastructure.
P2 Hard fork BTS-PQ-1 2027 H2 - 2028 H1 WP-C2/C3 merged; readiness gate G1 (below)
passed; testnet rehearsal WP-X4 green; mainnet
activation.
P3 Migration campaign 2028-2029 Witness PQ key rotation complete;
exchange/custodian SDK conformance program
running; migration dashboard public;
confidential-ops exit window executed; sunset vote
taken (2029).


## Page 23

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 22
Phase Window Exit criteria (all required)
P4 Legacy sunset 2030 Gate G2 passed; new legacy-only transactions
rejected at T; unmigrated accounts frozen with
recovery window; balance_claim disabled;
enforcement aligned with IR 8547 deprecation.
P5 Pure-PQ preferred 2031 Hybrid optional (still verified); default client posture
pure PQ; .gov-aligned profile available; aligned with
CNSA full QR and EO signature dates.
P6 Legacy disallowed 2032-2035 PQ-signed checkpoints cover full history;
libsecp256k1 removable from new-node binaries;
historical verification via checkpoints; aligned with
IR 8547 disallowance.
10.2 Readiness gates (reviewer point 4, made binding)
A fork that consensus nodes adopt but wallets cannot sign is not a migration; it is an outage. The hard fork
therefore activates on gates, not dates. The calendar above is the planning envelope; the actual trigger is Gate G1,
and no amount of schedule pressure waives it.
Gate G1 - hard fork activation (BTS-PQ-1)
ALL of: (a) bitshares-core release candidate with WP-C0..C3 merged, replay-validated on a mainnet snapshot; (b) bitshares-js
3.x and python-bitshares 0.8.x released with PQ signing and PQ memos, each with at least 30 days in production use on
testnet; (c) at least 80 percent of active witnesses publicly committed to the upgrade with PQ block-signing keys
pre-registered; (d) at least two independent block explorers rendering PQ transactions; (e) exchange/custodian conformance
suite passing for every listing that represents more than 1 percent of tracked volume; (f) emergency rollback plan rehearsed. If
any item slips, the fork date slips with it.
Gate G2 - legacy sunset T (target 2030)
ALL of: (a) at least 90 percent of active-account value (measured by 180-day balance activity) migrated to PQ authorities; (b)
every major exchange/custodian integration PQ-capable; (c) sunset drill executed on testnet including the freeze/recovery
path; (d) governance vote passed with the minimum participation threshold; (e) recovery mechanism staffed and published for
users who miss the window.
The freeze/recovery policy for unmigrated accounts: after T, an unmigrated account cannot initiate transactions,
but any owner demonstrating control via the recovery process (signed legacy message verified by the
arbitration/committee path, or the account's brainkey presented out-of-band through support channels for
wallet-provider accounts) can trigger a one-time assisted migration. The policy is deliberately conservative
because it is the most contentious element of the entire program; its final form is a governance decision recorded
in BSIP-144, and this spec's job is to make the mechanism possible, not to pre-empt the vote.
10.3 Governance and funding
The BSIP package (Appendix C) moves through the existing BitShares proposal and witness-activated hard fork
process, rehearsed on the public testnet line before mainnet. Funding runs through the on-chain worker-proposal
system with a budget covering: toolchain revival, fc/core PQ development, three client libraries, independent
audits (fc PQ module, JS PQ path, Python PQ path, P2P handshake), FIPS/ACVP test integration, exchange


## Page 24

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 23
coordination, and multi-year maintenance ownership for the revived JS and Python repositories. A named
maintenance owner (person or team) for each client library is a condition of the worker proposal: reviving a library
into a second dormancy would waste the entire program. Program metrics are published continuously: percent of
accounts migrated, percent of PQ transactions and memos, witness PQ adoption, exchange readiness, CBOM
coverage, replay time, state size, and the sunset countdown.
11. Risk Register and Crypto-Agility
Risk Likelihood Impact Mitigation (owner)
Lattice cryptanalysis
advances
(Anthropic-style or
better)
Low near-term Severe Hybrid transition keeps the
classical leg; agility slots for
SLH-DSA and HQC; monitor
NIST/NSA; no panic (current
results are galactic). [arch]
Classical 256-bit ECC
break (the PP-26-4956
scenario)
Unknown Severe Migration is already the plan;
hybrid signatures keep the PQ leg;
pre-positioned emergency sunset
guard can advance T rapidly;
witness drill rehearsed. [core]
State bloat degrades
nodes/explorers
Medium High Fee policy (BSIP-142);
hash-committed authority option;
per-block signature budget;
witness sizing guidance. [core]
User inaction / lost
brainkeys
High Medium Brainkey-compatible derivation
(no new backup); migration
wizard; fee rebates; multi-year
notice; freeze-with-recovery.
[clients]
Dormant libraries stay
dormant
Medium-high High Revive with named maintenance
owners as a worker-proposal
condition; conformance suite
keeps ecosystem honest.
[governance]
JS side channels
(unaudited noble)
Medium Medium WASM liboqs for high-value
signing; verification-only noble
policy; independent audit as
release gate. [js]
HSM / hardware-wallet
gap
High (certain, near-term) Medium Track vendor PQC firmware
(Thales, Utimaco, AWS
CloudHSM roadmaps); custodian
guidance in WP-P3; document the
gap honestly. [ecosystem]
TLS cert ecosystem
immaturity
Medium Low Hybrid KEX now (confidentiality
is protected); P-384 interim certs;
private ML-DSA pinning; adopt
Let's Encrypt MTC when GA
(early Feb 2027 target). [infra]
Chain split / replay
failure
Low Severe Testnet rehearsal gate; PQ
checkpoints; witness coordination
drill; rollback plan. [core]


## Page 25

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 24
Risk Likelihood Impact Mitigation (owner)
Confidential-ops
governance backlash
Medium-high Medium Stakeholder program (Section
6.2); separate vote; 12-month exit
window; privacy roadmap
documented. [governance]
Exchange non-readiness
blocks the fork
Medium High Gate G1(e) makes it explicit;
conformance suite; exchange
sandbox in WP-X4; fork slips
rather than breaking custody.
[ecosystem]
11.1 Agility rules (structural, not aspirational)
1. No hard-coded key or signature sizes anywhere: all lengths derive from the variant registry.
2. Algorithm choices are externalized into chain parameters / config, not compiled assumptions.
3. Every protocol negotiation has downgrade protection (P2P handshake, peer hello extensions).
4. The variant registry reserves tags for HQC (FIPS 207 expected ~2027) and FN-DSA (FIPS 206, still draft) so
adoption is a parameter change plus a library update, not a rewrite.
5. The BSIP process owns the registry: adding an algorithm is a governance act with test vectors and an interop
matrix run, mirroring how this spec's own algorithms were added.
12. Prohibitions (Do Not Do)
1. Do NOT ship a P-384-only hard fork as the PQC upgrade. It is Shor-vulnerable, deprecated after 2030 under
IR 8547, and wastes the one-time coordination budget.
2. Do NOT remove secp256k1 verification of historical blocks; replay must always work (PQ-signed
checkpoints are the path to eventually dropping the code).
3. Do NOT fork secp256k1-zkp toward a p384 variant; deprecate confidential operations instead.
4. Do NOT use SLH-DSA as the default for any authority tier (not CNSA-approved; opt-in escape hatch only,
with fee warning). Do NOT use HashML-DSA (CNSA disallows), HSS/XMSSMT (CNSA disallows), or
stateful LMS/XMSS for account keys.
5. Do NOT depend on FN-DSA before FIPS 206 final, or HQC before FIPS 207 final.
6. Do NOT assume pure ML-DSA TLS certificates are Web-PKI-ready; hybrid KEX plus interim certs is the
posture until MTC/composite matures.
7. Do NOT use @noble/post-quantum for high-value browser signing without the WASM/native backend or a
completed independent audit.
8. Do NOT defer the memo fix to the hard fork; the PQ1 interim registry closes the new-data SNDL window
months earlier.
9. Do NOT leave the node toolchain on Ubuntu 20.04 / OpenSSL 1.1.1 / Boost 1.74-era constraints; nothing
PQC links there.


## Page 26

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 25
10. Do NOT ignore HTLC weak hashlocks and unclaimed balance_claim; both are quantum-forgeable fund-loss
paths.
11. Do NOT let the hard fork activate on a calendar date without gates G1; client readiness is a release
condition.
12. Do NOT revive python-bitshares or bitshares-js without a named maintenance owner; a second dormancy
wastes the program.
13. Library Contracts for the UI Rebuild
bitshares-ui is out of scope for modification, but it will be rebuilt from scratch against the libraries this spec
produces. To make that rebuild possible without re-litigating decisions, the libraries MUST expose the following
contracts; they are acceptance criteria for WP-J4 and WP-P1 and freeze at their respective 3.x / 0.8 releases.
Contract Provider Content
Key type registry bitshares-js, python-bitshares Enum of key variants with metadata: human label,
byte size, CNSA-compliance flag, fee tier; UI
renders badges and warnings from this table, never
hard-codes.
Migration wizard API both libraries derivePQKeys(brainkey, accountIndex) -> {owner,
active, memo}; buildMigrateOp(account) ->
account_migrate_pq operation; estimateFees(op) ->
fee breakdown; status of each authority (legacy / PQ
/ mixed).
Memo API both libraries encodePQMemo(recipientRegistryEntry, plaintext) /
decodePQMemo(memo, myKeys); PQ1 interim
format behind the same interface; explicit error
taxonomy (key-not-found, fingerprint-mismatch,
legacy-format).
Wallet v2 both libraries create/upgrade/import APIs with Argon2id
parameters built in; migration from v1 wallet files;
explicit error on weak passwords.
Node capability
negotiation
bitsharesjs-ws Connection exposes negotiated TLS group, node PQ
features, chain hard-fork state; UI uses it to warn
users connecting to stale infrastructure.
Fee and size estimator both libraries Serialized-transaction size and fee prediction per
signature tier (legacy / PQ / hybrid / SLH-DSA
opt-in) so the UI can warn before signing.
Sunset status both libraries getSunsetStatus() -> {date, phase, accountMigrated}
driving the countdown and freeze-messaging UI.


## Page 27

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 26
Appendix A. Acceptance Test Index
ID Work package Gate
AX-0 WP-C0 toolchain Suite green on Ubuntu 24.04 / OpenSSL 3.5 / AWS-LC;
PQ round-trip per backend
AX-1 WP-C1 fc PQ ACVP KATs pass on 3 backends; dudect spot checks;
fixtures exported
AX-2 WP-C2 protocol Golden serialization fixtures; mixed-authority E2E on
private chain
AX-3 WP-C3 consensus Snapshot replay; testnet HF rehearsal; sunset-guard drill
AX-4 WP-C4 P2P 20-node mixed mesh 24 h; MITM fails closed; 1M fuzz
iterations
AX-5 WP-C5 deprecations Post-gate rejections; unblind vectors; historical replay
intact
AX-6 WP-C6 API/plugins Explorer queries; elasticsearch reindex
AX-7 WP-C7 release Dual-signature verification; reproducible build match
AX-8 WP-C8 registry JS and Python wallets exchange PQ1 memo pre-fork
AX-J0..J5 JS packages Modernized CI; byte-identical serialization; KATs +
policy gates; wallet v2; ui-kit; audit + release
AX-P0..P4 Python packages KATs; CLI migration E2E; JS interop both directions;
conformance suite; release
AX-X1..X4 Cross-repo CBOMs published; BSIPs with vectors; interop matrix
green; testnet rehearsal with 90% witness participation
Appendix B. Branch and Merge Order
Merge order is a topological sort of Figure 2. Within the C++ trunk: pq0, then pq1 (both land early and
independently); pq2 stacks on pq1; pq3 stacks on pq2; pq4, pq5, pq6 merge around the critical path in that order
of preference; pq7 and pq8 are independent and early; release/7.1.x-PQ is cut from main after pq3 plus whatever
of pq4-pq6 is ready; pq9 (sunset enforcement) lands after the fork, gated by governance. The JS fork: jq0 first,
then jq1 on jq0, jq2 on jq1, jq3 parallel, jq4 last, cut 3.x-PQ. The Python fork: pq0-graphenelib, then
pq1-bitshares, pq2 parallel, pq3, cut 0.8-PQ. Cross-repo soft dependencies (serialization contracts, interop
vectors) are delivered as fixture files through the x/interop-matrix repo so no branch ever waits on a foreign
repository's merge.


## Page 28

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 27
Appendix C. BSIP Cross-Reference
BSIP Title Spec section
BSIP-137 Variant public key and signature types
(stable tags, encodings)
3.2 (S-1, S-2)
BSIP-138 PQ key derivation from brainkeys
(HKDF-SHA-384) + golden vectors
3.3
BSIP-139 PQ memo format (ML-KEM-1024 +
AES-GCM, hybrid combiner) and PQ1
interim
5.2, 5.3
BSIP-140 No-fork PQ key registry
(custom_operation format, fingerprints,
quorum option)
5.3
BSIP-141 Confidential operations deprecation and
exit window
6.1, 6.2
BSIP-142 Fee schedule, size limits, signature-byte
budget, rebates
4.2
BSIP-143 HTLC hash set + balance_claim sunset 6.3
BSIP-144 Legacy sunset T, freeze/recovery policy,
emergency guard
3.4, 10.2
BSIP numbers are reserved placeholders for the governance process; if the real numbers differ at submission time,
the content mapping above is what carries, not the numbers. The identifier-hash migration option (S-4) is
deliberately not its own BSIP in the first package: it ships as a fork-gated option inside BSIP-137 and is only
activated by a future vote if the community wants new-era transaction ids to change, since that choice affects
every off-chain integration.
Appendix D. Verified Economics Computations
All Section 4 figures derive from the companion script scripts/pqc_economics.py, which encodes FIPS
203/204/205 parameter sizes (ML-DSA-87: pk 2592 B, sig 4627 B; ML-KEM-1024: ek/ct 1568 B, dk 3168 B;
SLH-DSA-256s: pk 64 B, sig 29,792 B; secp256k1: pk 33 B compressed, compact sig 65 B) and computes every
derived quantity: size ratios (78.5x keys, 71.2x signatures), per-account state (99 B to 7,776 B; 7.78 GB per
million accounts; 96 B per account hash-committed), transaction sizes (265 B to 4,827 B pure / 4,892 B hybrid;
330 B to 9,454 B for 2-of-3), throughput ceilings at 2 MB per 3-second block (2,638 to 145 tx/s), chain growth at
10 tx/s (0.08 to 1.52 TB/yr), memo sizes (158 B to 1,677 B pure / 1,743 B hybrid), fee units (1 to 5 KBYTE units),
and daily block-signature growth (131 MB/day at 28,800 blocks). The script prints each value; the document
quotes them verbatim; the build agent re-runs the script when any parameter changes rather than editing numbers
by hand.


## Page 29

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 28
Appendix E. References
1. NIST IR 8547, Transition to Post-Quantum Cryptography Standards (final), Oct 27, 2026.
2. NSA, Commercial National Security Algorithm Suite 2.0 (CNSSP-15) and FAQ v2.2, Oct 2026.
3. NSA Cybersecurity Advisory PP-26-4956, Immediate Actions to Push Toward Post-Quantum, Dec 2026.
4. NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA), Aug 2024; SP 800-227 (KEM
recommendations) final Sep 2025; SP 800-208 (LMS/XMSS).
5. RFC 10024, Post-Quantum Traditional Hybrid Key Exchange in TLS 1.3, Aug 2026.
6. EO 14412 (Jun 2026) and OMB M-26-15 (Jun 2026), federal PQC migration timelines.
7. Let's Encrypt, A Post-Quantum Future / Cryptographic Algorithm Plans, Jun and Dec 2026 (MTC with
ML-DSA targeting early Feb 2027).
8. Anthropic, lattice cryptanalysis papers, Nov 30, 2026; Cloudflare and PQShield response analyses.
9. AWS-LC FIPS 3.1 (CMVP-validated ML-KEM) and FIPS 4.x (ML-DSA) documentation; OpenSSL 3.5
post-quantum readiness documentation.
10. BitShares repositories: bitshares-core (release 7.0.4, Oct 2026, Ubuntu 20.04-based Docker), bitshares-js,
bitsharesjs-ws, python-bitshares (v0.7.1, May 2022), python-graphenelib; BitShares core documentation and
release notes.
11. BitShares improvement proposals referenced: BSIP-0051 (confidential transactions), BSIP-44/64 (HTLC);
graphene P2P documentation.


## Page 30

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 1.0 - December 2026 30
Appendix F. Domain separation strings

F.4 Memo context strings (PQ memos, BSIP-139)

The PQ memo module derives its AES-256-GCM key from the ML-KEM-1024 shared secret via HKDF-SHA-384 with an
explicit domain-separation context string bound into the HKDF ``info`` parameter. The context string prevents
key-unknown-key-share and re-encapsulation attacks by binding both public keys and the ciphertext into the
derivation input.

Canonical context strings (ASCII bytes):

| Context | String | Use |
|---------|--------|-----|
| Memo envelope base | ``BTS-PQ-memo-v1`` | Base domain-separation prefix for all PQ memo key derivation |
| Hybrid memo | ``BTS-PQ-memo-v1-hybrid`` | Hybrid-transition-window memos (classical ECDH + ML-KEM-1024 combiner) |
| Pure PQ memo | ``BTS-PQ-memo-v1-pq`` | Post-sunset-T pure PQ memos (ML-KEM-1024 only) |

Python reference (``repos/python-bitshares/bitsharesbase/pq/memo.py``, function ``_context``, lines 51-61):

    h = hashlib.sha384()
    h.update(b"BTS-PQ-memo-v1" + (b"-hybrid" if hybrid else b"-pq"))
    h.update(sender_ek)
    h.update(recipient_ek)
    h.update(ciphertext)
    return h.digest()

The resulting digest is the HKDF ``info`` input:
``backend.hkdf_sha384(ikm=shared_secret, salt=b"", info=context, length=32)``.

**Implementation status (resolved, FIXME-ses-20261211-000107):** The C++ consensus implementation
(``repos/bitshares-core/libraries/protocol/pq_memo.cpp``) now matches the Python reference exactly:
``memo_context()`` computes SHA-384("BTS-PQ-memo-v1" || ("-hybrid" if hybrid else "-pq") || sender_ek || recipient_ek || ciphertext)
as the HKDF-SHA-384 ``info``, selecting exactly one suffix (never both) and matching the Python reference byte-for-byte.
The wire format is the canonical flat payload
(version || sender_ek || kem_ct || nonce || aead_ct) byte-identical to Python/JS SDKs.
Cross-client PQ memo interop is verified (see Session Summary 2026-12-14, Cross-Repo Memo Interop).
Cross-client PQ memo interop is verified (see Session Summary 2026-12-14, Cross-Repo Memo Interop).

