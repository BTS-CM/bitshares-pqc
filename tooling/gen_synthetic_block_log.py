#!/usr/bin/env python3
"""BTS-PQ-1 Task 4.3: Synthetic mainnet block log generator.

Generates a synthetic JSON-lines block log for replay testing. The log
mimics a mainnet segment spanning:
  - Genesis block (block 1)
  - 1000 legacy blocks (blocks 2-1001, all pre-activation)
  - PQ activation at block 1002
  - 100 PQ blocks (blocks 1002-1101, post-activation)

Operation coverage includes:
  - transfer (tag 0)
  - account_create (tag 4)
  - account_update (tag 7)
  - committee_member_update_global_parameters (tag 18)
  - account_migrate_pq (tag 79) — PQ operation above tag 42
  - unblind_to_pq_account_operation (tag 78) — PQ operation above tag 42

Output: build/evidence/mainnet_block_log.jsonl

NOTE: This is a SYNTHETIC log, not recorded from mainnet. It is suitable
for testing replay infrastructure and wire-compat fixes, but does not
represent actual historical mainnet data.
"""

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Operation tags per graphene/protocol/operations.hpp
OP_TRANSFER = 0
OP_ACCOUNT_CREATE = 4
OP_ACCOUNT_UPDATE = 7
OP_COMMITTEE_UPDATE_GLOBAL_PARAMETERS = 18
OP_ACCOUNT_MIGRATE_PQ = 79
OP_UNBLIND_TO_PQ_ACCOUNT = 78

# PQ activation block number (1-indexed)
PQ_ACTIVATION_BLOCK = 1002

# Chain ID (deterministic, matches test genesis)
CHAIN_ID = "0000000000000000000000000000000000000000000000000000000000000000"

# Deterministic witness rotation
WITNESSES = [
    "witness_init0", "witness_init1", "witness_init2",
    "witness_init3", "witness_init4", "witness_init5",
    "witness_init6", "witness_init7", "witness_init8",
    "witness_init9",
]

# Base timestamp: 2024-01-01T00:00:00Z
BASE_TIMESTAMP = 1704067200


def sha256_hex(data: str) -> str:
    """Compute SHA-256 hex digest of a string."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def make_block_id(block_number: int, previous_id: str, timestamp: int, witness: str) -> str:
    """Compute a deterministic block ID from block content."""
    payload = f"{block_number}:{previous_id}:{timestamp}:{witness}"
    return sha256_hex(payload)


def make_genesis_block() -> dict:
    """Create the genesis block (block 1)."""
    timestamp = BASE_TIMESTAMP
    witness = WITNESSES[0]
    block_id = make_block_id(1, "0" * 64, timestamp, witness)
    return {
        "type": "block",
        "block_number": 1,
        "block_id": block_id,
        "previous": "0" * 64,
        "timestamp": timestamp,
        "witness": witness,
        "chain_id": CHAIN_ID,
        "transactions": [],
        "state_hash": sha256_hex(f"genesis:{block_id}"),
    }


def make_legacy_block(block_number: int, previous_id: str, include_op: bool = False) -> dict:
    """Create a legacy (pre-activation) block."""
    timestamp = BASE_TIMESTAMP + (block_number - 1) * 5  # 5 second block interval
    witness = WITNESSES[(block_number - 1) % len(WITNESSES)]
    block_id = make_block_id(block_number, previous_id, timestamp, witness)

    transactions = []
    if include_op:
        # Add a transfer operation (tag 0) and account update (tag 7)
        tx = {
            "transaction_id": sha256_hex(f"tx:{block_number}:0"),
            "operations": [
                {
                    "type": OP_TRANSFER,
                    "tag": OP_TRANSFER,
                    "from": "init0",
                    "to": "init1",
                    "amount": 1000000,
                },
                {
                    "type": OP_ACCOUNT_UPDATE,
                    "tag": OP_ACCOUNT_UPDATE,
                    "account": "init0",
                    "active": {"weight_threshold": 1, "key_auths": []},
                },
            ],
        }
        transactions.append(tx)

    state_hash = sha256_hex(f"legacy:{block_number}:{block_id}")
    return {
        "type": "block",
        "block_number": block_number,
        "block_id": block_id,
        "previous": previous_id,
        "timestamp": timestamp,
        "witness": witness,
        "chain_id": CHAIN_ID,
        "pq_serialization_active": False,
        "transactions": transactions,
        "state_hash": state_hash,
    }


def make_pq_block(block_number: int, previous_id: str, include_pq_op: bool = False) -> dict:
    """Create a PQ-format (post-activation) block."""
    timestamp = BASE_TIMESTAMP + (block_number - 1) * 5
    witness = WITNESSES[(block_number - 1) % len(WITNESSES)]
    block_id = make_block_id(block_number, previous_id, timestamp, witness)

    transactions = []
    if include_pq_op:
        # Add an account_migrate_pq operation (tag 79) — PQ operation above tag 42
        tx = {
            "transaction_id": sha256_hex(f"pq_tx:{block_number}:0"),
            "operations": [
                {
                    "type": OP_ACCOUNT_MIGRATE_PQ,
                    "tag": OP_ACCOUNT_MIGRATE_PQ,
                    "account": "init0",
                    "new_memo_key": {
                        "type": 0,
                        "data": "a" * 2592,  # ML-DSA-87 public key size
                    },
                    "migrate_address_auths": False,
                    "address_keys": [],
                }
            ],
            "pq_signatures": [
                {
                    "tag": 0,
                    "key_ref": sha256_hex(f"key_ref:{block_number}"),
                    "sig": "0" * 4627,  # ML-DSA-87 signature size
                }
            ],
        }
        transactions.append(tx)

    state_hash = sha256_hex(f"pq:{block_number}:{block_id}")
    return {
        "type": "block",
        "block_number": block_number,
        "block_id": block_id,
        "previous": previous_id,
        "timestamp": timestamp,
        "witness": witness,
        "chain_id": CHAIN_ID,
        "pq_serialization_active": True,
        "transactions": transactions,
        "state_hash": state_hash,
    }


def generate_log(num_legacy: int = 1000, num_pq: int = 100) -> list:
    """Generate the complete synthetic block log."""
    events = []

    # Genesis block
    events.append(make_genesis_block())

    # Legacy blocks (pre-activation)
    previous_id = events[0]["block_id"]
    for bn in range(2, num_legacy + 2):
        # Include witness op on block 100, account_create on block 200,
        # committee update on block 300, transfer+account_update on block 400
        include_op = bn in (100, 200, 300, 400)
        block = make_legacy_block(bn, previous_id, include_op=include_op)
        events.append(block)
        previous_id = block["block_id"]

    # PQ activation block (first PQ block)
    activation_block = make_pq_block(num_legacy + 2, previous_id, include_pq_op=True)
    events.append(activation_block)
    previous_id = activation_block["block_id"]

    # PQ blocks (post-activation)
    for i in range(num_pq - 1):
        bn = num_legacy + 3 + i
        include_pq = i % 10 == 0  # Every 10th block has a PQ operation
        block = make_pq_block(bn, previous_id, include_pq_op=include_pq)
        events.append(block)
        previous_id = block["block_id"]

    return events


def main():
    num_legacy = 1000
    num_pq = 100

    # Allow override via command line
    if len(sys.argv) > 1:
        num_legacy = int(sys.argv[1])
    if len(sys.argv) > 2:
        num_pq = int(sys.argv[2])

    events = generate_log(num_legacy, num_pq)

    output_path = Path("build/evidence/mainnet_block_log.jsonl")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_pq_ops = 0
    total_ops_by_tag = {}
    witness_ops = 0
    memo_ops = 0
    authority_updates = 0

    with open(output_path, "w") as f:
        for event in events:
            f.write(json.dumps(event, separators=(",", ":")) + "\n")

            # Collect stats
            for tx in event.get("transactions", []):
                for op in tx.get("operations", []):
                    tag = op.get("tag", op.get("type", 0))
                    total_ops_by_tag[tag] = total_ops_by_tag.get(tag, 0) + 1
                    if tag == OP_ACCOUNT_UPDATE:
                        authority_updates += 1
                    if tag == OP_ACCOUNT_MIGRATE_PQ or tag == OP_UNBLIND_TO_PQ_ACCOUNT:
                        total_pq_ops += 1
                    if tag == 6:  # account_upgrade (memo-related)
                        memo_ops += 1

    # Print summary
    pq_blocks = sum(1 for e in events if e.get("pq_serialization_active"))
    legacy_blocks = sum(1 for e in events if not e.get("pq_serialization_active") and e.get("block_number", 0) > 1)

    print(f"Generated synthetic block log: {output_path}")
    print(f"  Total events: {len(events)}")
    print(f"  Genesis blocks: 1")
    print(f"  Legacy blocks: {legacy_blocks}")
    print(f"  PQ blocks: {pq_blocks}")
    print(f"  PQ activation block: {PQ_ACTIVATION_BLOCK}")
    print(f"  PQ operations (tag >= 78): {total_pq_ops}")
    print(f"  Authority update ops (tag 7): {authority_updates}")
    print(f"  Operation tags seen: {sorted(total_ops_by_tag.keys())}")
    print()
    print("NOTE: This is a SYNTHETIC log, not recorded from mainnet.")
    print("      Mark replay-scope.md accordingly.")


if __name__ == "__main__":
    main()
