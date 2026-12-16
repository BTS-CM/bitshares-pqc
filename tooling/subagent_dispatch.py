#!/usr/bin/env python3
"""Dispatch investigation subagents for each conflict group.

Subagents are read-only auditors: they investigate files, run tests, collect JSON evidence.
They never edit code and never commit. The main agent (dispatcher) writes code and commits.

Usage:
    python3 tooling/subagent_dispatch.py <group_id>
    # or run all groups:
    python3 tooling/subagent_dispatch.py all

Outputs JSON evidence to build/audit-round-1/<group_id>.json
"""

import json
import os
import sys
from datetime import datetime

WORKSPACE = "/workspace"
AUDIT_DIR = os.path.join(WORKSPACE, "build", "audit-round-1")

GROUPS = {
    "A": {
        "items": ["R0-CM-01", "R0-BF-01", "R0-CM-03"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/.gitmodules",
            "repos/bitshares-core/CMakeLists.txt",
            "repos/bitshares-core/libraries/fc/CMakeLists.txt",
            "repos/bitshares-core/.github/workflows/build-and-test.ubuntu-release.yml",
        ],
        "prompt_template": "Investigate build unblocker items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) current state of the code, (2) exact file paths and line numbers involved, (3) blockers to fixing, (4) recommended first item to fix, (5) difficulty estimate 1-8. Return JSON with keys: group_id, items, files_involved, findings (array of {item_id, file, line_numbers, current_state, blocker, recommended_first, difficulty}).",
    },
    "B": {
        "items": ["R2-LC-01", "R2-LC-02", "R2-LC-04", "R3-API-01", "R3-API-02"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/protocol/include/graphene/protocol/types.hpp",
            "repos/bitshares-core/libraries/protocol/types.cpp",
            "repos/bitshares-core/libraries/protocol/include/graphene/protocol/authority.hpp",
        ],
        "prompt_template": "Investigate authority serialization items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) current state of the code, (2) exact file paths and line numbers involved, (3) whether FC_REFLECT uses weight_threshold or _weight_threshold, (4) whether to_variant/from_variant exist for public_key_type, (5) operator< implementation details, (6) blockers, (7) recommended first item. Return JSON with keys: group_id, items, files_involved, findings (array of {item_id, file, line_numbers, current_state, blocker, recommended_first, difficulty}).",
    },
    "C": {
        "items": ["R2-HF-01", "R2-HF-02", "R2-HF-03", "Qwen C1", "Qwen C10"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/chain/db_block.cpp",
            "repos/bitshares-core/libraries/chain/chain_parameters.cpp",
            "repos/bitshares-core/libraries/chain/database.cpp",
        ],
        "prompt_template": "Investigate hardfork safety items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) current state of serialization_format_for_block(), (2) whether activation height is recorded immutably in global_property, (3) whether pq_activation_block_num can be set by committee proposal, (4) compute_state_hash() per-block cost, (5) is_pq_serialization_active() implementation and whether it checks governance latch, (6) blockers, (7) recommended first item. Return JSON.",
    },
    "D": {
        "items": ["R4-PT-01", "R4-PT-02", "R4-PT-03", "R4-PT-04", "R4-PT-05", "GLM F17", "Qwen I14"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/net/stcp_socket.cpp",
            "repos/bitshares-core/libraries/net/node.cpp",
            "repos/bitshares-core/libraries/net/include/graphene/net/message.hpp",
            "repos/bitshares-core/libraries/net/include/graphene/net/core_messages.hpp",
            "repos/bitshares-core/libraries/protocol/pq_key.cpp",
        ],
        "prompt_template": "Investigate P2P transport items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) message_header struct size and fields, (2) node_id_t type definition, (3) stcp_socket.cpp seal/nonce logic, (4) node.cpp transcript signature and rekey ordering, (5) pq_key_id() hash algorithm, (6) blockers, (7) recommended first item. Return JSON.",
    },
    "E": {
        "items": ["Deepseek CORE-01", "Deepseek CORE-02", "Deepseek CORE-03", "Deepseek CORE-04", "Deepseek CORE-05", "Deepseek CORE-06", "Deepseek CORE-07", "Deepseek CORE-08", "Deepseek CORE-09", "Arena R3-PV-01", "Arena R3-PV-09", "Arena R3-KR-01", "Arena R3-KR-02", "Arena R3-KR-03", "Arena R3-CA-01", "Arena R3-PV-06"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/chain/database/evaluator.cpp",
            "repos/bitshares-core/libraries/protocol/transaction.cpp",
            "repos/bitshares-core/libraries/chain/account_evaluator.cpp",
            "repos/bitshares-core/libraries/chain/block.cpp",
            "repos/bitshares-core/libraries/protocol/pq_authorization.hpp",
        ],
        "prompt_template": "Investigate PQ authority consensus items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) current PQ weight accumulation logic (additive vs all-keys), (2) whether classical early-return is guarded by has_pq_keys, (3) whether tx digest byte is used as PQ presence flag, (4) hybrid tag-3 classical leg verification, (5) validate_pq_signee callers, (6) account_migrate_pq address_keys handling, (7) blockers, (8) recommended first item. Return JSON.",
    },
    "F": {
        "items": ["R3-API-05", "R3-API-08"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/app/database_api.cpp",
            "repos/bitshares-core/tests/tests/api_arity_tests.cpp",
        ],
        "prompt_template": "Investigate API surface items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) get_pq_migration_stats implementation and O(N) scan, (2) api_arity_tests.cpp current BOOST_CHECK cases, (3) whether check_api_arity.py exists, (4) blockers, (5) recommended first item. Return JSON.",
    },
    "G": {
        "items": ["GLM F9", "R4-PM-02", "R4-PM-05", "R4-W2-01", "R4-W2-02", "R4-PM-07"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/wallet/wallet_sign.cpp",
            "repos/bitshares-core/libraries/wallet/wallet.cpp",
            "repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet_structs.hpp",
            "repos/bitshares-core/libraries/chain/confidential_evaluator.cpp",
        ],
        "prompt_template": "Investigate wallet V2 items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) encrypt_keys() key derivation (constant string vs user password), (2) FC_REFLECT(wallet_data) includes local_memo_store?, (3) unlock() key derivation matches encrypt_keys()?, (4) kdf_identifier field exists?, (5) confidential_evaluator.cpp exit window logic, (6) blockers, (7) recommended first item. Return JSON.",
    },
    "H": {
        "items": ["R4-PM-01", "R4-PM-03"],
        "repos": ["bitshares-core"],
        "files": [
            "repos/bitshares-core/libraries/protocol/pq_memo.cpp",
            "repos/bitshares-core/libraries/protocol/pq_key.cpp",
        ],
        "prompt_template": "Investigate PQ memo items {items} in repos/bitshares-core. Read the files: {files}. For each item report: (1) derive_memo_key() classical secret handling, (2) pq_memo_envelope wire format fields, (3) pq_public_key_type vs pq_kem_key_type existence, (4) key_id() hash algorithm, (5) blockers, (6) recommended first item. Return JSON.",
    },
    "I": {
        "items": ["JS items", "Python items", "formal/docs/R7-PR items"],
        "repos": ["bitshares-js", "python-bitshares", "workspace"],
        "files": [
            "repos/bitshares-js/lib/serializer/src/operations.js",
            "repos/bitshares-js/lib/serializer/src/types.js",
            "repos/python-bitshares/bitsharesbase/objects.py",
            "repos/python-bitshares/bitsharesbase/pq/memo.py",
            "repos/python-bitshares/bitsharesbase/pq/variants.py",
            "formal/pq_authority/model.py",
            "formal/pq_authority/PQAuthority.tla",
            "docs/security-target.md",
            "docs/attack-tree.md",
        ],
        "prompt_template": "Investigate independent workstream items across repos/bitshares-js, repos/python-bitshares, and workspace formal/docs. Read the files: {files}. For each area report: (1) current PQ variant serialization state, (2) memo.py hybrid classical leg, (3) variants.py KEM key support, (4) formal model four-class classification correctness, (5) security-target.md 7 non-guarantees alignment with A3 4.15, (6) attack-tree.md priced attacks count, (7) blockers, (8) recommended first item. Return JSON.",
    },
}

def main():
    group_id = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs(AUDIT_DIR, exist_ok=True)

    if group_id == "all":
        ids = list(GROUPS.keys())
    else:
        ids = [group_id]

    for gid in ids:
        g = GROUPS[gid]
        prompt = g["prompt_template"].format(items=", ".join(g["items"]), files=", ".join(g["files"]))
        evidence = {
            "group_id": gid,
            "items": g["items"],
            "repos": g["repos"],
            "files": g["files"],
            "investigation_prompt": prompt,
            "auditor_model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "status": "dispatched",
        }
        out_path = os.path.join(AUDIT_DIR, f"group_{gid}.json")
        with open(out_path, "w") as f:
            json.dump(evidence, f, indent=2)
        print(f"Wrote investigation plan for group {gid} -> {out_path}")

if __name__ == "__main__":
    main()
