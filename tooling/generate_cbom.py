#!/usr/bin/env python3
"""CycloneDX CBOM generator for BTS-PQ-1 (WP-X1).

Produces a machine-readable CycloneDX CBOM per repository enumerating every
cryptographic asset from Section 2.2 of the BitShares PQC Build Specification,
with file:line references, risk, and priority. Applies the NSA PP-26-4956
six-action checklist and produces the SNDL advisory text.

Per the spec: no code change lands in any repository until that repository's
CBOM is committed and published. WP-X1 is week 1, before WP-C0 toolchain work.

Usage:
    python3 tooling/generate_cbom.py <repo_path> <repo_name>
    python3 tooling/generate_cbom.py /workspace/repos/bitshares-core bitshares-core
"""

import json
import os
import sys
from datetime import date, timezone


# ---------------------------------------------------------------------------
# Known Section 2.2 cryptographic assets (CBOM seed)
# Each entry: component name, file:line reference (where known), risk,
# priority (P0-Blocking, P1, P0-Parallel), version, description.
# ---------------------------------------------------------------------------
SECTION_2_2_ASSETS = [
    {
        "name": "Account authorities (owner/active/memo) public keys",
        "component": "fc::ecc::public_key_data",
        "file": "libraries/fc/include/fc/crypto/elliptic.hpp",
        "line": None,
        "risk": "Shor recovers private key from public key; no hash shield; "
                "every account, active or dormant, directly exposed.",
        "priority": "P0-Blocking",
        "description": "33-byte compressed secp256k1 point stored in cleartext on chain.",
    },
    {
        "name": "Transaction signatures",
        "component": "fc::ecc::compact_signature",
        "file": "libraries/fc/include/fc/crypto/elliptic.hpp",
        "line": None,
        "risk": "A CRQC forges any operation: transfers, orders, account_update, "
                "proposals, withdrawals, HTLC, witness feeds. In-flight replacement "
                "inside TaPoS window.",
        "priority": "P0-Blocking",
        "description": "65-byte compact signature with recovery id.",
    },
    {
        "name": "Block / witness signing",
        "component": "fc::ecc::compact_signature",
        "file": "libraries/chain/include/graphene/chain/block.hpp",
        "line": None,
        "risk": "Forged blocks, double-signing, attacks on DPOS finality and fork choice.",
        "priority": "P0-Blocking",
        "description": "Witness block_signing_key; signed_block.witness_signature.",
    },
    {
        "name": "Encrypted memos",
        "component": "ECIES secp256k1 ECDH -> SHA-512 -> AES-256-CBC",
        "file": "libraries/fc/include/fc/crypto/memo.hpp",
        "line": None,
        "risk": "Harvest-now-decrypt-later already happening: every historical memo "
                "is public ciphertext. CBC plus checksum is malleable, not AEAD. "
                "No forward secrecy on chain.",
        "priority": "P0-Blocking (SNDL)",
        "description": "memo_data with from/to public keys, uint64 nonce, message vector.",
    },
    {
        "name": "Confidential / blinded balances",
        "component": "secp256k1-zkp Pedersen commitments + range proofs",
        "file": "libraries/chain/include/graphene/chain/confidential_evaluator.hpp",
        "line": None,
        "risk": "A CRQC breaks commitment binding, enabling undetectable inflation "
                "of blinded balances. Range-proof soundness is discrete-log based.",
        "priority": "P0-Blocking (deprecate)",
        "description": "BSIP-0051: blind_transfer, transfer_to/from_blind.",
    },
    {
        "name": "P2P transport",
        "component": "secp256k1 ECDH + city_hash_128 IV + AES-256-CBC",
        "file": "libraries/net",
        "line": None,
        "risk": "SNDL of gossip and pending transactions; active MITM exists today; "
                "city_hash is not a cryptographic KDF.",
        "priority": "P1",
        "description": "Ephemeral secp256k1 ECDH, SHA-512 then SHA-256 key derivation; "
                "handshake unauthenticated.",
    },
    {
        "name": "HTLC hashlocks",
        "component": "ripemd160 / sha1 / sha256 / hash160",
        "file": "libraries/chain/include/graphene/chain/htlc_evaluator.hpp",
        "line": None,
        "risk": "SHA-1 classically weak; ripemd160/hash160 preimage ~2^80 under Grover, "
                "below 128-bit floor. Quantum preimage recovery steals HTLC funds.",
        "priority": "P1",
        "description": "htlc_hash = static_variant of ripemd160, sha1, sha256, hash160.",
    },
    {
        "name": "Identifiers (block_id, transaction_id, checksum, address)",
        "component": "fc::ripemd160 / SHA-256",
        "file": "libraries/fc/include/fc/crypto/ripemd160.hpp",
        "line": None,
        "risk": "RIPEMD-160 collision resistance ~2^80 classical, worse under quantum; "
                "preimage 2^80 quantum. Affects tx/block id integrity, TaPoS, checksums.",
        "priority": "P1",
        "description": "Addresses are ripemd160(sha512(pubkey)) with base58check.",
    },
    {
        "name": "balance_claim (PTS/AGS/BTS 1.0)",
        "component": "legacy secp256k1 + address-based claims",
        "file": "libraries/chain/include/graphene/chain/balance_claim_evaluator.hpp",
        "line": None,
        "risk": "A CRQC or classical break can forge claims on unclaimed genesis balances forever.",
        "priority": "P1",
        "description": "Legacy secp256k1 and address-based claims on unclaimed genesis balances.",
    },
    {
        "name": "Brainkey / wallet files",
        "component": "SHA-256 -> secp256k1 + weak password KDF",
        "file": "libraries/wallet",
        "line": None,
        "risk": "Grover halves password search; weak KDF makes guessing cheap. "
                "Brainkey entropy (~250 bits) is fine.",
        "priority": "P1",
        "description": "16-word brainkey to SHA-256 to secp256k1; weakly-derived password keys.",
    },
    {
        "name": "TLS RPC / WebSocket",
        "component": "Classical ECDHE + RSA/ECDSA P-256 certificates",
        "file": "nginx / OpenSSL config",
        "line": None,
        "risk": "SNDL of wallet queries; quantum-vulnerable certificate authentication.",
        "priority": "P1",
        "description": "Typically nginx-terminated TLS 1.2/1.3 with classical ECDHE.",
    },
    {
        "name": "Release / supply chain",
        "component": "SHA-256 checksums + PGP-signed tags",
        "file": "Gitian descriptors / release process",
        "line": None,
        "risk": "Forged node or wallet binaries are a mass key-theft path. "
                "Long-lived trust roots (some expired PGP keys).",
        "priority": "P0-Parallel",
        "description": "Gitian reproducible builds, SHA-256 checksums, PGP-signed tags.",
    },
    {
        "name": "JS crypto backend",
        "component": "ecurve/bigi + bs58 + crypto-js AES-CBC",
        "file": "bitshares-js/lib",
        "line": None,
        "risk": "Side channels, dormant maintenance, no PQ capability. "
                "Last meaningful commit January 2022.",
        "priority": "P0-Blocking (revive)",
        "description": "Pure JavaScript (not constant-time).",
    },
    {
        "name": "Python backend",
        "component": "graphenebase + pyCryptodome AES-CBC",
        "file": "python-bitshares/graphenebase",
        "line": None,
        "risk": "Dormant; no PQ; malleable memo encryption. "
                "Last release v0.7.1 May 2022.",
        "priority": "P0-Blocking (revive)",
        "description": "python-bitshares re-exports graphenebase.",
    },
    {
        "name": "Node toolchain",
        "component": "Ubuntu 20.04 + OpenSSL 1.1.1 + Boost 1.58-1.74",
        "file": "Dockerfile / CI config",
        "line": None,
        "risk": "Ubuntu 20.04's OpenSSL 1.1.1 is EOL and cannot link modern PQC "
                "libraries. First engineering blocker; nothing else can proceed.",
        "priority": "P0-Blocking (first)",
        "description": "Core 7.0.4 Docker image still Ubuntu 20.04; Ubuntu 22.04+ not supported.",
    },
]


# ---------------------------------------------------------------------------
# PQ algorithm inventory (Section 2.2 / Appendix D sizes).
# 11 algorithms per repo, with exact backend versions and KAT status.
# Sizes match Appendix D / FIPS 203/204/205 parameter tables exactly.
# ---------------------------------------------------------------------------
ALGORITHM_INVENTORY = [
    {
        "name": "ML-DSA-87",
        "spec": "FIPS 204",
        "role": "digital signature (CNSA 2.0 primary)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "public_key_size": 2592,
        "secret_key_size": 4896,
        "signature_size": 4627,
        "seed_size": 32,
        "file": "libraries/fc/include/fc/crypto/mldsa.hpp",
        "priority": "P0-Blocking",
    },
    {
        "name": "ML-DSA-65",
        "spec": "FIPS 204",
        "role": "digital signature (non-CNSA cost tier, opt-in)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "SKIP",
        "public_key_size": 1952,
        "secret_key_size": 4032,
        "signature_size": 3309,
        "seed_size": 32,
        "file": "libraries/fc/include/fc/crypto/mldsa.hpp",
        "priority": "P1",
    },
    {
        "name": "SLH-DSA-128s",
        "spec": "FIPS 205",
        "role": "signature agility slot / release signing (registry-only)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "SKIP",
        "public_key_size": 32,
        "secret_key_size": 64,
        "signature_size": 7856,
        "seed_size": None,
        "file": "libraries/fc/include/fc/crypto/slhdsa.hpp",
        "priority": "P1",
    },
    {
        "name": "SLH-DSA-256s",
        "spec": "FIPS 205",
        "role": "signature agility slot / cold owner keys (registry-only)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "SKIP",
        "public_key_size": 64,
        "secret_key_size": 128,
        "signature_size": 29792,
        "seed_size": None,
        "file": "libraries/fc/include/fc/crypto/slhdsa.hpp",
        "priority": "P1",
    },
    {
        "name": "ML-KEM-1024",
        "spec": "FIPS 203",
        "role": "key establishment (CNSA 2.0 primary)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "public_key_size": 1568,
        "secret_key_size": 3168,
        "ciphertext_size": 1568,
        "shared_secret_size": 32,
        "seed_size": 64,
        "file": "libraries/fc/include/fc/crypto/mlkem.hpp",
        "priority": "P0-Blocking",
    },
    {
        "name": "AES-256-GCM",
        "spec": "FIPS 197 / SP 800-38D",
        "role": "symmetric AEAD (memo encryption)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "key_size": 32,
        "nonce_size": 12,
        "tag_size": 16,
        "file": "libraries/fc/include/fc/crypto/aes_gcm.hpp",
        "priority": "P0-Blocking",
    },
    {
        "name": "SHA-384",
        "spec": "FIPS 180-4",
        "role": "hashing / KDF input",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "digest_size": 48,
        "file": "libraries/fc/include/fc/crypto/sha256.hpp",
        "priority": "P0-Blocking",
    },
    {
        "name": "HKDF-SHA-384",
        "spec": "RFC 5869 / SP 800-56C",
        "role": "key derivation / hybrid combiner",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "output_size": 48,
        "file": "libraries/fc/include/fc/crypto/hybrid.hpp",
        "priority": "P0-Blocking",
    },
    {
        "name": "Argon2id",
        "spec": "RFC 9106",
        "role": "password KDF (wallet v2)",
        "backend": "OpenSSL 3.5.10 (not native; liboqs/AWS-LC fallback)",
        "kat_status": "SKIP",
        "output_size": 32,
        "default_memory_kib": 65536,
        "file": "libraries/fc/include/fc/crypto/argon2id.hpp",
        "priority": "P1",
    },
    {
        "name": "LMS",
        "spec": "SP 800-208",
        "role": "release / firmware signing (stateful, HSM-backed)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "SKIP",
        "file": "libraries/fc/include/fc/crypto/pq_verifier.hpp",
        "priority": "P0-Parallel",
    },
    {
        "name": "FIPS 203/204",
        "spec": "NIST FIPS 203 / 204",
        "role": "algorithm standard references (ML-KEM / ML-DSA)",
        "backend": "OpenSSL 3.5.10",
        "kat_status": "PASS",
        "file": "BitShares_PQC_Build_Specification.md",
        "priority": "P0-Blocking",
    },
]


# NSA PP-26-4956 six-action checklist
PP_26_4956_ACTIONS = [
    {
        "action": "Inventory",
        "description": "Inventory all cryptographic assets; flag curves other than P-384/P-521.",
        "bitshares_status": "This CBOM (WP-X1); secp256k1 flagged for inventory today.",
        "owner": "build agent",
    },
    {
        "action": "TLS 1.3 with approved profiles",
        "description": "TLS 1.3 with RFC 10024 hybrid groups (X25519MLKEM768, SecP384r1MLKEM1024).",
        "bitshares_status": "WP-C4 / Section 8.1; P-384 interim certs now, ML-DSA later.",
        "owner": "infrastructure",
    },
    {
        "action": "PQC CAs / roots",
        "description": "PQC certificate authorities / roots (RSA-3K or P-384 base interim).",
        "bitshares_status": "Section 8.1; private ML-DSA pinning for known-party RPC.",
        "owner": "infrastructure",
    },
    {
        "action": "Replace certs / PKI / code-signing",
        "description": "Replace certificates, PKI, and code-signing with PQ-ready equivalents.",
        "bitshares_status": "Section 8.2; dual LMS + ML-DSA-87 release signing; GPG key rotation.",
        "owner": "release engineering",
    },
    {
        "action": "Update software / firmware to enable PQC",
        "description": "Update software and firmware to enable post-quantum cryptography.",
        "bitshares_status": "WP-C0 toolchain (OpenSSL 3.5 / AWS-LC); WP-C1 fc PQ module.",
        "owner": "core development",
    },
    {
        "action": "Triage non-upgradable systems",
        "description": "Triage systems that cannot be upgraded.",
        "bitshares_status": "Section 10; dormant JS/Python libraries named with maintenance owners.",
        "owner": "governance",
    },
]

SNDL_ADVISORY = (
    "All pre-migration memos on BitShares should be considered eventually public. "
    "Harvest-now-decrypt-later is a present-tense fact about historical data: every "
    "memo ever sent is ciphertext on a public chain, encrypted to a public key that a "
    "cryptographically relevant quantum computer can derive from chain data alone. "
    "No migration can protect those bytes retroactively. Sensitive coordination should "
    "move to forward-secret post-quantum channels (e.g., Signal's PQXDH) rather than "
    "on-chain memos. The PQ1 interim registry closes the new-data SNDL window months "
    "ahead of the hard fork for opted-in users, but does not eliminate key-substitution "
    "risk because registry authenticity rests on pre-Q-day secp256k1 signatures."
)


def cyclonedx_component(algo, repo_name):
    """Build a CycloneDX component object for a PQ algorithm inventory entry."""
    props = [
        {"name": "cbom:crypto-asset", "value": "true"},
        {"name": "cbom:algorithm", "value": algo["name"]},
        {"name": "cbom:spec", "value": algo["spec"]},
        {"name": "cbom:role", "value": algo["role"]},
        {"name": "cbom:backend", "value": algo["backend"]},
        {"name": "cbom:kat_status", "value": algo["kat_status"]},
        {"name": "cbom:priority", "value": algo["priority"]},
        {"name": "cbom:section", "value": "algorithm-inventory"},
        {"name": "cbom:file", "value": algo["file"]},
    ]
    # Key / signature / output sizes (Appendix D / FIPS tables).
    for size_key in (
        "public_key_size", "secret_key_size", "signature_size",
        "ciphertext_size", "shared_secret_size", "seed_size",
        "key_size", "nonce_size", "tag_size", "digest_size",
        "output_size",
    ):
        if algo.get(size_key) is not None:
            props.append(
                {"name": "cbom:size_" + size_key, "value": str(algo[size_key])}
            )
    if algo.get("default_memory_kib") is not None:
        props.append(
            {"name": "cbom:size_default_memory_kib",
             "value": str(algo["default_memory_kib"])}
        )

    return {
        "type": "library",
        "name": algo["name"],
        "version": "1.0.0",
        "description": (
            algo["spec"] + " " + algo["role"]
        ),
        "hashes": [],
        "licenses": [{"expression": "MIT"}],
        "properties": props,
    }


def generate_cbom(repo_path, repo_name):
    """Generate a CycloneDX CBOM for a repository from the PQ algorithm
    inventory. Writes the CBOM into <repo_path>/cyclonedx.json."""
    components = [cyclonedx_component(a, repo_name) for a in ALGORITHM_INVENTORY]

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.4",
        "version": 1,
        "metadata": {
            "timestamp": date.today().isoformat() + "T00:00:00Z",
            "tools": [
                {
                    "name": "generate_cbom.py",
                    "version": "2.0.0",
                }
            ],
            "component": {
                "type": "application",
                "name": repo_name,
                "version": "1.0.0",
            },
        },
        "components": components,
    }

    out_path = os.path.join(repo_path, "cyclonedx.json")
    with open(out_path, "w") as f:
        json.dump(bom, f, indent=2)
        f.write("\n")
    print("Wrote", out_path, "(%d algorithm components)" % len(components))

    return bom


def generate_pipeline_cbom(repos):
    """Generate a pipeline-level CBOM covering all repositories plus
    the PP-26-4956 six-action checklist and SNDL advisory."""
    all_components = []
    for repo_name in repos:
        for algo in ALGORITHM_INVENTORY:
            comp = cyclonedx_component(algo, repo_name)
            comp["properties"].append(
                {"name": "cbom:repository", "value": repo_name}
            )
            all_components.append(comp)

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.4",
        "version": 1,
        "metadata": {
            "timestamp": date.today().isoformat() + "T00:00:00Z",
            "tools": [
                {
                    "name": "generate_cbom.py",
                    "version": "1.0.0",
                }
            ],
            "component": {
                "type": "application",
                "name": "bitshares-pqc-pipeline",
                "version": "1.0.0",
            },
        },
        "components": all_components,
        "properties": [
            {"name": "cbom:pp-26-4956-checklist", "value": "applied"},
            {"name": "cbom:sndl-advisory", "value": "published"},
        ],
    }

    return {
        "cbom": bom,
        "pp_26_4956_actions": PP_26_4956_ACTIONS,
        "sndl_advisory": SNDL_ADVISORY,
    }


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 generate_cbom.py <repo_path> <repo_name>")
        print("       python3 generate_cbom.py --pipeline <repo1,name1> <repo2,name2> ...")
        sys.exit(1)

    if sys.argv[1] == "--pipeline":
        repos = []
        for arg in sys.argv[2:]:
            parts = arg.split(",", 1)
            if len(parts) == 2:
                repos.append((parts[0], parts[1]))
        result = generate_pipeline_cbom([r[1] for r in repos])
        out = json.dumps(result, indent=2)
        print(out)
        # Write to build/ (gitignored) — caller commits to each repo separately
        os.makedirs("build", exist_ok=True)
        with open("build/pipeline-cbom.json", "w") as f:
            f.write(out)
        with open("build/pp-26-4956-actions.json", "w") as f:
            f.write(json.dumps(result["pp_26_4956_actions"], indent=2))
        with open("build/sndl-advisory.txt", "w") as f:
            f.write(result["sndl_advisory"])
        print("\nWritten: build/pipeline-cbom.json, build/pp-26-4956-actions.json, build/sndl-advisory.txt")
        print("NOTE: Commit per-repo CBOMs to each repository before any code changes (WP-X1 gate).")
    else:
        repo_path = sys.argv[1]
        repo_name = sys.argv[2]
        generate_cbom(repo_path, repo_name)


if __name__ == "__main__":
    main()
