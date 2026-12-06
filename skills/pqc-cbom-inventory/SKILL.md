---
name: pqc-cbom-inventory
description: >
  Use when producing the CycloneDX CBOM per repository (WP-X1, week 1,
  P0-Parallel): enumerating every cryptographic asset from Section 2.2,
  applying the NSA PP-26-4956 six-action checklist to BitShares
  infrastructure, and producing the SNDL advisory text. The CBOM is the
  input to every later decision and must be machine-readable before any
  code changes. Triggers: reviewing CBOM generation, the crypto inventory
  table, and the six-action checklist application.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC CBOM Inventory

## Overview

WP-X1 x/cbom-inventory produces a machine-readable CycloneDX CBOM per
repository enumerating every cryptographic asset from Section 2.2 of the
spec: account authorities (secp256k1 public_key_data), transaction
signatures (compact_signature), block/witness signing, encrypted memos
(ECIES secp256k1 ECDH to SHA-512 to AES-256-CBC), confidential balances
(secp256k1-zkp Pedersen commitments and range proofs), P2P transport
(secp256k1 ECDH + city_hash_128 IV + AES-256-CBC), HTLC hashlocks
(ripemd160/sha1/sha256/hash160), identifiers (ripemd160/SHA-256),
balance_claim (legacy secp256k1), brainkey/wallet files (SHA-256 to
secp256k1, weak password KDFs), TLS RPC/WebSocket (classical ECDHE,
RSA/ECDSA P-256), release/supply chain (SHA-256 checksums, PGP-signed
tags), JS crypto backend (ecurve/bigi, bs58, crypto-js AES-CBC), Python
backend (graphenebase, pyCryptodome AES-CBC), and the node toolchain
(Ubuntu 20.04, OpenSSL 1.1.1 EOL). The CBOM also applies the NSA
PP-26-4956 six-action checklist (inventory; TLS 1.3 with approved
profiles/RFC 10024 hybrids; PQC CAs/roots; replace certs/PKI/code-signing;
update software/firmware; triage non-upgradable systems) to BitShares
infrastructure, plus the SNDL advisory text. CBOMs are committed to each
repo and published on the docs site. The build agent MUST regenerate this
as a machine-readable CBOM per repo in WP-X1 before any code changes.

## When to Use

- Generating CycloneDX CBOM per repository (bitshares-core, fc,
  graphene, bitshares-js, python-bitshares)
- Enumerating every cryptographic asset from Section 2.2 with risk/priority
- Applying the PP-26-4956 six-action checklist to BitShares infrastructure
- Producing the SNDL advisory text (historical memos eventually public)
- Committing CBOMs to each repo and publishing on docs site
- Verifying CBOM exists before any code changes (WP-X1 is week 1, before
  WP-C0)

Do NOT use for: auditing a specific crypto primitive (use the
repo-specific audit skills), or release signing (pqc-release-supply-chain).

## Rules (no exceptions)

1. **CBOM before code.** No code change lands until the CBOM for that repo
   is committed and published; WP-X1 is week 1, before WP-C0 toolchain
   work.
2. **Machine-readable CycloneDX.** CBOMs are machine-readable CycloneDX
   with cryptographic components enumerated; not a markdown list.
3. **Every Section 2.2 asset enumerated.** Each asset carries: current
   crypto (verified in source), risk, priority (P0-Blocking, P1,
   P0-Parallel), and the code path (file:line).
4. **PP-26-4956 six actions applied.** Inventory; TLS 1.3 with approved
   profiles (RFC 10024 hybrids); PQC CAs/roots (RSA-3K or P-384 base
   interim); replace certs/PKI/code-signing; update software/firmware to
   enable PQC; triage non-upgradable systems.
5. **SNDL advisory text.** All pre-migration memos are considered
   eventually public; sensitive coordination moves to forward-secret PQ
   channels off-chain.
6. **Committed to each repo.** CBOM files live in each repository and are
   published on the docs site.

## Checklist (every item, in order)

1. **bitshares-core CBOM.** CycloneDX for bitshares-core (vendors fc +
   graphene): every cryptographic asset in the C++ stack with file:line
   references, risk, and priority.
2. **fc CBOM.** CycloneDX for bitshares-fc: ECC backend, memo helpers,
   hash functions (ripemd160, sha1, sha224, sha256), key data types.
3. **graphene CBOM.** CycloneDX for graphene: chain consensus crypto,
   authority types, signature types, P2P transport crypto.
4. **bitshares-js CBOM.** CycloneDX for bitshares-js (+ bitsharesjs-ws):
   ecurve/bigi, bs58, crypto-js AES-CBC, memo encryption.
5. **python-bitshares CBOM.** CycloneDX for python-bitshares (+
   python-graphenelib): graphenebase, pyCryptodome AES-CBC, memo.py.
6. **Six-action checklist applied.** Each PP-26-4956 action annotated with
   BitShares-specific status and owner.
7. **SNDL advisory text.** Written and published; states historical memos
   are eventually public.
8. **CBOMs committed and published.** Committed to each repo; published on
   the docs site.
9. **Pre-code gate confirmed.** No code changes in any repo until its CBOM
   is committed.

## Output

```json
{"skill":"pqc-cbom-inventory","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","tip":"<commit>",
 "findings":[{"id":"CB-01","severity":"Critical|Important|Minor|Note","check":"cbom-before-code|cyclonedx-machine-readable|section-2-2-assets|six-action-checklist|sndl-advisory|committed-published|pre-code-gate","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["repos not inventoried"]}
```

Severity: `Critical` = code change landed without a committed CBOM,
CBOM not machine-readable CycloneDX, a Section 2.2 asset missing from the
CBOM, SNDL advisory missing. `Important` = six-action checklist action
not applied, CBOM not published to docs site, risk/priority missing on an
asset. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Any commit to a repo before that repo's CBOM is committed.
- CBOM is a markdown list rather than CycloneDX.
- A Section 2.2 asset (e.g., HTLC hashlocks, balance_claim, brainkey
  wallet files) absent from the CBOM.
- No SNDL advisory text published.
- Six-action checklist not annotated with BitShares-specific status.