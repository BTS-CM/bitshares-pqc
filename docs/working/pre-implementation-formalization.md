# Pre-Implementation Formalization — BTS-PQ-1 Hard Fork

## Context and Constraints

| Factor | Value |
|--------|-------|
| Funding | Zero |
| Developers | One (you) |
| Primary agentic assistance | Nemotron agent (this session) |
| Target readiness | 2035-ready by early 2027 |
| Dedicated time | 90 days |
| Network status | Live, value-bearing |
| Spec | BitShares_PQC_Build_Specification.md (BTS-PQ-1, Rev 1.0, Dec 2026) |

This is a **consensus-critical, multi-repo, post-quantum migration** on a live financial network. The economics (Appendix D) are stark: ML-DSA-87 keys are 78.5× larger than secp256k1, signatures 71.2× larger, per-account state grows from 99 B to 7,776 B (7.78 GB per 1M accounts), and throughput at 2 MB/3s blocks drops from 2,638 tx/s to 145 tx/s. Two of the five codebases are dormant (bitshares-js last meaningful commit January 2022; python-bitshares v0.7.1 May 2022). The node toolchain (Ubuntu 20.04, OpenSSL 1.1.1 EOL) cannot link modern PQC libraries.

With zero funding and one developer, this plan is **ruthlessly scoped**: readiness, not activation. The goal for the 90 days is to make the system *2035-ready* — all P0-Blocking work packages complete, Gate G1 passable, the legacy path frozen and sunset-ready — without attempting a mainnet fork activation within the window.

---

## Phase 0: Pre-Implementation Formalization (Days 0–14)

Per the spec, **WP-X1 (CBOM inventory) is week 1 and must exist before any code changes**. Per AGENTS.md culture rules, **no inline scripts** — everything lives in `tooling/`. Nothing in this phase touches consensus code.

### 1. Directory scaffolding

Create the directories AGENTS.md declares but that do not yet exist:

```
tooling/          # wrappers, auditors, repair tools (never inline)
build/            # audit-round evidence, replay/soak scope docs, invariant checks
build/fixtures/   # interop golden vectors shared across core/JS/Python
scripts/          # companion economics script pqc_economics.py (Appendix D)
docs/             # BSIP drafts 137-144, deviation notes, migration guide
```

Deliverable: empty directory tree in place; `.gitignore` or equivalent so `build/` is not committed.

### 2. CBOM generator (WP-X1) — the hard pre-code gate

Build a tool in `tooling/` that emits machine-readable CycloneDX CBOMs for each repository:
- bitshares-core (vendors fc + graphene in-tree)
- bitshares-fc (submodule at `libraries/fc`)
- bitshares-js
- python-bitshares

Each CBOM enumerates every Section 2.2 cryptographic asset with file:line references, risk, and priority (P0-Blocking, P1, P0-Parallel):
- Account authorities (secp256k1 public_key_data)
- Transaction signatures (compact_signature)
- Block/witness signing
- Encrypted memos (ECIES secp256k1 ECDH → SHA-512 → AES-256-CBC)
- Confidential balances (secp256k1-zkp Pedersen commitments, range proofs)
- P2P transport (secp256k1 ECDH + city_hash_128 IV + AES-256-CBC)
- HTLC hashlocks (ripemd160/sha1/sha256/hash160)
- Identifiers (ripemd160/SHA-256)
- balance_claim (legacy secp256k1)
- Brainkey/wallet files (SHA-256 to secp256k1, weak password KDFs)
- TLS RPC/WebSocket (classical ECDHE, RSA/ECDSA P-256)
- Release/supply chain (SHA-256 checksums, PGP-signed tags)
- JS crypto backend (ecurve/bigi, bs58, crypto-js AES-CBC)
- Python backend (graphenebase, pyCryptodome AES-CBC)
- Node toolchain (Ubuntu 20.04, OpenSSL 1.1.1 EOL)

Apply the NSA PP-26-4956 six-action checklist to BitShares infrastructure and produce the SNDL advisory text (historical memos are eventually public).

**Rule:** No code change lands in any repository until that repository's CBOM is committed.

### 3. Economics script `scripts/pqc_economics.py` (Appendix D)

All Section 4 figures derive from this script; the build agent must not re-derive by hand. Encode FIPS 203/204/205 parameter sizes:
- ML-DSA-87: pk 2592 B, sig 4627 B
- ML-KEM-1024: ek/ct 1568 B, dk 3168 B
- SLH-DSA-256s: pk 64 B, sig 29,792 B
- secp256k1: pk 33 B compressed, compact sig 65 B

Compute every derived quantity: size ratios, per-account state, transaction sizes, throughput ceilings at 2 MB/3s blocks, chain growth at 10 tx/s, memo sizes, fee units, daily block-signature growth. The script prints each value; the document quotes them verbatim; re-run when any parameter changes.

### 4. Baseline recording (audit-director discipline)

Before any branch work, record baselines so you can verify auditors never committed and diff after every round:

```bash
git -C /workspace rev-parse HEAD                                  # workspace baseline
git -C /workspace/repos/bitshares-core rev-parse HEAD            # core baseline
git submodule status                                             # fc submodule pin
```

If you create worktrees, record every worktree HEAD as well. After each audit round, diff against these baselines.

### 5. Skill coverage audit

Review the 12 new PQC skills against the spec work packages (WP-C0..C8, WP-J0..J5, WP-P0..P4, WP-X1..X4). Confirm each skill's acceptance criteria map to the spec's AX-x acceptance tests. Verify no gap between spec work packages and skill coverage. The 50 skills in `skills/` are the audit workforce for this build.

### 6. Gate G1 and Gate G2 formalization (Section 10.2)

The fork activates on gates, not dates. Write these down as explicit checklists:

**Gate G1 — hard fork activation (BTS-PQ-1)**
- (a) bitshares-core release candidate with WP-C0..C3 merged, replay-validated on a mainnet snapshot
- (b) bitshares-js 3.x and python-bitshares 0.8.x released with PQ signing and PQ memos, each with 30 days in production use on testnet
- (c) ≥80% of active witnesses publicly committed with PQ block-signing keys pre-registered
- (d) ≥2 independent block explorers rendering PQ transactions
- (e) exchange/custodian conformance suite passing for every listing >1% of tracked volume
- (f) emergency rollback plan rehearsed

**Gate G2 — legacy sunset T (target 2030)**
- (a) ≥90% of active-account value migrated to PQ authorities
- (b) every major exchange/custodian integration PQ-capable
- (c) sunset drill executed on testnet including freeze/recovery path
- (d) governance vote passed with minimum participation threshold
- (e) recovery mechanism staffed and published

For the 90-day window, the objective is to make G1 *passable*, not necessarily to activate.

### 7. Branch topology and merge order (Appendix B)

Formalize the topological sort before creating the first branch:

- **C++ trunk:** pq0 → pq1 → pq2 → pq3 (critical path), then pq4–pq6 around it; pq7 and pq8 independent and early; release/7.1.x-PQ cut from main after pq3 plus whatever of pq4–pq6 is ready; pq9 (sunset enforcement) lands after the fork, gated by governance.
- **JS fork:** jq0 → jq1 → jq2 → jq3 → jq4 → cut 3.x-PQ.
- **Python fork:** pq0-graphenelib → pq1-bitshares → pq2/pq3 → cut 0.8-PQ.
- **Cross-repo soft dependencies** (serialization contracts, interop vectors) delivered as fixture files through `build/fixtures/` so no branch waits on a foreign repository's merge.

Absolute rules: no branch mixes repos; no branch merges with a failing acceptance test.

### 8. Dormant library revival strategy (single-dev constraint)

bitshares-js and python-bitshares are dormant. The spec requires a named maintenance owner for each as a worker-proposal condition — reviving into a second dormancy wastes the program. With zero funding and one developer, you are the maintenance owner by default. Decide this explicitly before WP-J0/WP-P0 begin: you own both libraries' revival and ongoing upkeep.

---

## Phase 1: Critical Path Execution (Days 15–90)

With formalization complete, execution begins on the P0-Blocking critical path:

| Week | Work Package | Repo | Label |
|------|-------------|------|-------|
| 3–4 | WP-C0 toolchain (Ubuntu 24.04, Boost 1.83+, OpenSSL 3.5, AWS-LC) | bitshares-core | P0-Blocking (first) |
| 3–4 | WP-X1 CBOM inventory | all repos | P0-Parallel |
| 5–6 | WP-C1 fc PQ crypto module | libraries/fc | P0-Blocking |
| 7–8 | WP-C2 protocol variant types | bitshares-core | P0-Blocking |
| 9–12 | WP-C3 consensus hard fork | bitshares-core | P0-Blocking |

JS and Python tracks run in parallel on separate forks (bitshares/pqc, bitshares/pqc-py) and merge around the critical path per Appendix B.

---

## What This 90-Day Window Does and Does Not Deliver

**Delivers:**
- Toolchain unblocked (nothing PQC links without it)
- fc PQ crypto module with ACVP KATs on all three backends
- Variant key/signature types adopted
- Consensus hard-fork code complete and replay-validated
- PQ1 memo registry shipping pre-fork (closes SNDL window for new data)
- JS and Python SDKs PQ-capable (3.x-PQ, 0.8-PQ)
- Wallet v2 (Argon2id + AES-256-GCM) across all clients
- CBOMs committed for every repo
- Gate G1 criteria defined and largely satisfiable
- Legacy path frozen security-patch-only

**Does not deliver (anti-goals, explicitly out of scope for 90 days):**
- Mainnet fork activation (Gate G1 is passable, not triggered)
- External paid audits (zero funding — self-audit via the 50 skills)
- Confidential-operations exit window execution (BSIP-141 governance track, post-90-days)
- Legacy sunset G2 (target 2030)
- HQC/FN-DSA agility slot activation (standards not final)

---

## Primary Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Toolchain blocker (Ubuntu 20.04 → 24.04) | WP-C0 first, weeks 3–4; nothing else can proceed until it clears |
| Dormant library revival | You are named maintenance owner; conformance suite keeps ecosystem honest |
| JS side channels (unaudited noble) | @noble/post-quantum verification-tier only; high-value signing via WASM liboqs; independent audit as 3.x ship gate |
| State bloat economics | Fee policy (BSIP-142), hash-committed authority option, per-block signature budget, witness sizing guidance |
| Single-dev bottleneck | Read-only audit subagents run in parallel; you write code sequentially, one logical change per commit |
| Zero funding | All audits internal via skills; no paid services; no external dependencies |

---

## Immediate Next Step

Begin Phase 0, item 1 (directory scaffolding) and item 3 (economics script) in parallel, then item 2 (CBOM generator). No consensus code changes until WP-X1 CBOMs are committed to each repo.
