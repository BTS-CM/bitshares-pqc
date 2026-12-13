#!/usr/bin/env python3
"""
Verify TODO.md completion status efficiently.

Usage:
  python3 tooling/verify_todo_completion.py [repo]

Checks git diff against audit baselines and verifies key code patterns
for Critical/Important findings. Outputs a machine-readable status map.
"""

import subprocess
import sys
import os
import re
from pathlib import Path

# Audit baselines from build/audit-round-*/SUMMARY.json
BASELINES = {
    0: "06f60c2552991e92806a1955241b7078c2d89385",
    1: "06f60c2552991e92806a1955241b7078c2d89385",
    2: "413ef963ec0bc92aaeeefe7e00212414ec2e8b21",
    3: "413ef963ec0bc92aaeeefe7e00212414ec2e8b21",
    4: "413ef963ec0bc92aaeeefe7e00212414ec2e8b21",
    5: "06f60c2552991e92806a1955241b7078c2d89385",
    6: "413ef963ec0bc92aaeeefe7e00212414ec2e8b21",
    7: "2084d0047d6980d58225d324a487e524e1a48d00",
    8: "2084d0047d6980d58225d324a487e524e1a48d00",
}

# Critical findings that reference specific file:line patterns to check
CHECKS = {
    "AD-01_round3": ("pq_verifier dual backend", ["libraries/fc/src/crypto/pq_verifier.cpp"], ["FC_PQ_REQUIRE_DUAL_VERIFIER", "AWS-LC", "liboqs"]),
    "AD-02_round3": ("fault injection", ["libraries/fc/src/crypto/pq_verifier.cpp"], ["inject_fault", "fault_kind"]),
    "AD-05_round3": ("signature_store key_ref", ["libraries/protocol/pq_authorization.hpp"], ["has_key_ref", "key_ref"]),
    "AD-06_round3": ("hybrid digest binding", ["libraries/protocol/transaction.cpp"], ["hybrid_leg_digest", "chain_id", "tx_digest"]),
    "AD-13_round3": ("PQ witness signing", ["libraries/protocol/block.cpp"], ["sign_pq", "ML-DSA", "pq_signing_key"]),
    "AD-14_round3": ("witness new_pq_signing_key", ["libraries/chain/committee_member_evaluator.cpp"], ["new_pq_signing_key", "witness_create", "witness_update"]),
    "AD-15_round3": ("PQ witness validation", ["libraries/chain/db_block.cpp"], ["validate_pq_signee", "PQ latch"]),
    "AD-20_round3": ("HQC/FN-DSA tags", ["libraries/protocol/include/graphene/protocol/pq_key.hpp"], ["tag 4", "tag 5", "HQC", "FN-DSA"]),
    "AD-25_round3": ("disabled_pq_schemes enforcement", ["libraries/chain/account_evaluator.cpp", "libraries/chain/committee_member_evaluator.cpp"], ["disabled_pq_schemes"]),
    "AD-27_round3": ("migrate_address_auths", ["libraries/chain/account_evaluator.cpp"], ["migrate_address_auths", "address_keys"]),
    "AD-31_round3": ("weight accumulator", ["libraries/protocol/include/graphene/protocol/authority.hpp"], ["uint64_t", "weight_type"]),
    "AD-15_round6": ("validate_pq_signee called", ["libraries/chain/db_block.cpp"], ["validate_pq_signee"]),
    "AD-16_round6": ("pq_authority_deadline enforced", ["libraries/chain/transfer_evaluator.cpp", "libraries/chain/db_maint.cpp"], ["pq_authority_deadline"]),
    "AD-20_round6": ("ECDH constant-time", ["libraries/fc/src/crypto/elliptic_secp256k1.cpp"], ["ecmult_const", "tweak_mul"]),
    "R8-AD-01_round8": ("PQ signature verification consensus", ["libraries/chain/db_block.cpp", "libraries/protocol/transaction.cpp"], ["pq_signature_store", "verify_authority"]),
    "R8-AD-03_round8": ("P2P bidirectional KEM", ["libraries/net/node.cpp"], ["ss_r2i", "ss_i2r", "lexicographic"]),
    "R8-AD-04_round8": ("hello_message field order", ["libraries/net/core_messages.hpp"], ["signed_shared_secret", "compact_signature"]),
    "R8-AD-08_round8": ("SLH-DSA CMake gate", ["libraries/fc/CMakeLists.txt"], ["FC_PQ_SLHDSA_AGILITY"]),
    "R8-AD-11_round8": ("LMS signing", ["tooling/release_sign.py"], ["LMS", "NotImplementedError"]),
    "R8-AD-12_round8": ("ML-DSA signing", ["tooling/release_sign.py"], ["ML-DSA-87", "NotImplementedError"]),
    "R8-AD-13_round8": ("PyPI trusted publishing", [".github/workflows/"], ["pypi-publish", "OIDC"]),
    "R8-AD-15_round8": ("Argon2id backend", ["libraries/fc/src/crypto/argon2id.cpp"], ["AWS-LC", "liboqs", "not available"]),
    "R8-AD-16_round8": ("wallet v2 format", ["libraries/wallet/wallet.cpp"], ["Argon2id", "AES-256-GCM", "version marker"]),
    "R8-AD-19_round8": ("recovery_commitment_evaluator", ["libraries/chain/"], ["recovery_commitment_evaluator", "pq_authority_deadline"]),
    "R8-AD-20_round8": ("PQ discovery API", ["libraries/app/database_api.cpp"], ["get_required_signatures_pq", "get_potential_signatures_pq", "create_witness_pq"]),
    "R8-AD-21_round8": ("weight accumulator uint64_t", ["libraries/protocol/include/graphene/protocol/authority.hpp"], ["uint64_t"]),
    "R8-AD-22_round8": ("validate_pq_governance_change", ["libraries/chain/committee_member_evaluator.cpp"], ["validate_pq_governance_change"]),
    "R8-AD-23_round8": ("validate_pq_signee in block header", ["libraries/chain/db_block.cpp"], ["validate_pq_signee", "validate_block_header"]),
    "R8-AD-25_round8": ("run.sh cross-check", ["formal/pq_authority/run.sh"], ["TLC", "cross-check"]),
    "R8-AD-26_round8": ("configs directory", ["formal/pq_authority/configs/"], []) ,
    "R8-AD-27_round8": ("attack-tree.md", ["docs/attack-tree.md"], []),
    "R8-AD-28_round8": ("BSIP-138 brainkey", ["libraries/wallet/wallet_sign.cpp"], ["HKDF-SHA-384", "brainkey"]),
    "R8-AD-29_round8": ("CBOM repo-specific", ["repos/*/cyclonedx.json"], []),
    "R8-AD-30_round8": ("wire fixture generators", ["tooling/"], ["gen_wire_fixtures"]),
    "R8-AD-31_round8": ("mainnet block log", ["tooling/replay_mainnet_log.py", "build/evidence/"], []),
    "R8-AD-32_round8": ("C++ brainkey PQ derivation", ["libraries/wallet/wallet.cpp"], ["hkdf_sha384_derive", "brainkey"]),
}

def git_changed_files(repo_path, since_commit):
    """Return list of files changed since since_commit."""
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", since_commit, "HEAD"],
            cwd=repo_path, capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return set()
        return set(result.stdout.strip().splitlines())
    except Exception:
        return set()

def check_pattern_in_files(repo_path, files, patterns):
    """Check if any pattern exists in any of the files."""
    results = {}
    for f in files:
        full_path = Path(repo_path) / f
        if not full_path.exists():
            results[f] = "MISSING_FILE"
            continue
        try:
            content = full_path.read_text(errors="ignore")
        except Exception:
            results[f] = "READ_ERROR"
            continue
        found = []
        for p in patterns:
            if p and re.search(re.escape(p), content):
                found.append(p)
        results[f] = found if found else "NOT_FOUND"
    return results

def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    repo_path = Path(repo).resolve()

    print(f"Repository: {repo_path}")
    print(f"Current HEAD: {subprocess.run(['git','rev-parse','HEAD'], cwd=repo_path, capture_output=True, text=True).stdout.strip()[:12]}")
    print()

    # Check each audit round baseline
    for round_num, baseline in BASELINES.items():
        changed = git_changed_files(repo_path, baseline)
        if changed:
            print(f"Round {round_num} baseline {baseline[:8]}: {len(changed)} files changed since baseline")
        else:
            print(f"Round {round_num} baseline {baseline[:8]}: no changes detected (or baseline not in history)")

    print()
    print("=== Critical finding pattern checks ===")
    for check_id, (desc, files, patterns) in sorted(CHECKS.items()):
        print(f"\n{check_id}: {desc}")
        results = check_pattern_in_files(repo_path, files, patterns)
        for f, res in results.items():
            status = "FOUND" if isinstance(res, list) else res
            patterns_str = ", ".join(res) if isinstance(res, list) else ""
            print(f"  {f}: {status} {patterns_str}")

if __name__ == "__main__":
    main()
