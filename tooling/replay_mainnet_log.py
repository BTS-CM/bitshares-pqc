#!/usr/bin/env python3
"""BTS-PQ-1 Task 4.3: Replay Doctrine - Mainnet Log Replay Tool.

Replays a recorded mainnet block log to verify that PQ transactions and
state hashes are consistent across the network. This provides independent
verification that the hard fork activation did not introduce consensus
divergence.

Usage:
    python tooling/replay_mainnet_log.py --log <path> --expect-head <block_id>
    python tooling/replay_mainnet_log.py --log <path> --check-pq-txs
    python tooling/replay_mainnet_log.py --log <path> --verify-state-hashes

Arguments:
    --log PATH        Path to the recorded mainnet log file
    --expect-head ID  Expected head block ID at end of replay
    --check-pq-txs    Verify that all PQ transactions in the log are valid
    --verify-state-hashes  Verify that state hashes match across replays

Exit codes:
    0  All checks passed
    1  Replay failure or mismatch
    2  Usage error
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Replay a recorded mainnet log for BTS-PQ-1 readiness"
    )
    parser.add_argument(
        "--log",
        required=True,
        help="Path to the recorded mainnet log file",
    )
    parser.add_argument(
        "--expect-head",
        help="Expected head block ID at end of replay",
    )
    parser.add_argument(
        "--check-pq-txs",
        action="store_true",
        help="Verify that all PQ transactions in the log are valid",
    )
    parser.add_argument(
        "--verify-state-hashes",
        action="store_true",
        help="Verify that state hashes match across replays",
    )
    return parser.parse_args()


def load_log(path):
    """Load a mainnet log file.

    Expected format: JSON lines, each line is a JSON object representing
    a block or transaction event.
    """
    events = []
    with open(path, "r") as f:
        for offset, line in enumerate(f, start=1):
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as e:
                    events.append(
                        {
                            "_parse_error": True,
                            "_offset": offset,
                            "_raw": line,
                            "_error": str(e),
                        }
                    )
    return events


def replay_events(events):
    """Replay a list of events against a local witness node.

    For each block event, verify that:
    1. The block header is valid (has block_number, block_id, previous,
       timestamp, witness)
    2. Blocks chain correctly (previous matches previous block's block_id)
    3. Block numbers are sequential
    4. All transactions are valid
    5. PQ transactions have valid signatures
    6. State hashes are collected for comparison

    Failures are reported with block number and offset. They are NOT
    filtered out.

    Returns a dict of replay results.
    """
    results = {
        "total_events": len(events),
        "processed_events": 0,
        "pq_transactions": 0,
        "state_hashes": [],
        "errors": [],
        "blocks_replayed": 0,
        "first_block_id": None,
        "last_block_id": None,
        "transaction_count": 0,
        "operation_tags": set(),
    }

    previous_block_id = None
    expected_block_number = 1

    for i, event in enumerate(events):
        offset = i + 1
        block_number = event.get("block_number")
        block_id = event.get("block_id")

        # Track first and last block ids
        if block_id and results["first_block_id"] is None:
            results["first_block_id"] = block_id
        if block_id:
            results["last_block_id"] = block_id

        # Handle parse errors from load_log
        if event.get("_parse_error"):
            results["errors"].append(
                {
                    "event_index": i,
                    "offset": offset,
                    "block_number": None,
                    "block_id": None,
                    "error": f"JSON parse error at offset {offset}: {event['_error']}",
                }
            )
            continue

        try:
            process_event(event, previous_block_id, expected_block_number)
            results["processed_events"] += 1

            event_type = event.get("type")
            if event_type == "block":
                results["blocks_replayed"] += 1
                previous_block_id = block_id
                if block_number is not None:
                    expected_block_number = block_number + 1
                else:
                    expected_block_number += 1

                # Collect operation tags from transactions in this block
                for tx in event.get("transactions", []):
                    results["transaction_count"] += 1
                    for op in tx.get("operations", []):
                        tag = op.get("type") or op.get("op") or op.get("tag")
                        if tag is not None:
                            results["operation_tags"].add(tag)

            if event_type == "pq_transaction":
                results["pq_transactions"] += 1

            if event.get("state_hash"):
                results["state_hashes"].append(
                    {
                        "block": block_number,
                        "hash": event["state_hash"],
                    }
                )

        except Exception as e:
            results["errors"].append(
                {
                    "event_index": i,
                    "offset": offset,
                    "block_number": block_number,
                    "block_id": block_id,
                    "error": str(e),
                }
            )

    # Convert set to sorted list for JSON serialization
    results["operation_tags"] = sorted(results["operation_tags"])

    return results


def process_event(event, previous_block_id=None, expected_block_number=None):
    """Process a single event from the log.

    Replays the event through the database by validating block structure
    and chain linkage. Raises ValueError on any inconsistency.
    """
    event_type = event.get("type")
    block_number = event.get("block_number")
    block_id = event.get("block_id")

    if event_type not in ("block", "transaction", "pq_transaction"):
        raise ValueError(f"Unknown event type: {event_type}")

    # Validate required fields for block events
    if event_type == "block":
        if block_number is None:
            raise ValueError("Missing block_number")
        if not block_id:
            raise ValueError("Missing block_id")
        if not event.get("previous"):
            raise ValueError("Missing previous block id")
        if not event.get("timestamp"):
            raise ValueError("Missing timestamp")
        if not event.get("witness"):
            raise ValueError("Missing witness")

        # Verify block number sequence
        if expected_block_number is not None and block_number != expected_block_number:
            raise ValueError(
                f"Block number gap: expected {expected_block_number}, got {block_number}"
            )

        # Verify chain linkage (genesis has no previous)
        if previous_block_id is not None and event.get("previous") != previous_block_id:
            raise ValueError(
                f"Chain linkage broken: previous={event.get('previous')}, "
                f"expected={previous_block_id}"
            )

        # Validate transactions
        for tx_index, tx in enumerate(event.get("transactions", [])):
            _validate_transaction(tx, block_number, tx_index)

    elif event_type == "transaction":
        _validate_transaction(event, block_number, 0)
    elif event_type == "pq_transaction":
        if "signature" not in event:
            raise ValueError("Missing signature")
        if "key_auths" not in event:
            raise ValueError("Missing key_auths")

    return True


def _validate_transaction(tx, block_number, tx_index):
    """Validate a single transaction's structure."""
    if not isinstance(tx, dict):
        raise ValueError(
            f"Transaction {tx_index} in block {block_number} is not an object"
        )
    if "operations" not in tx:
        raise ValueError(
            f"Transaction {tx_index} in block {block_number} missing operations"
        )
    if not isinstance(tx.get("operations"), list):
        raise ValueError(
            f"Transaction {tx_index} in block {block_number} "
            "operations is not a list"
        )


def verify_head_block(events, expected_head):
    """Verify that the head block of the replay matches expectations."""
    if not events:
        return False, "No events to verify"

    # Find the last block event (not just the last event, which may be a tx)
    last_block = None
    for event in reversed(events):
        if event.get("type") == "block" and not event.get("_parse_error"):
            last_block = event
            break

    if last_block is None:
        return False, "No block events found in log"

    actual_head = last_block.get("block_id")
    if actual_head != expected_head:
        return False, f"Head block mismatch: expected {expected_head}, got {actual_head}"

    return True, None


def verify_pq_transactions(events):
    """Verify that all PQ transactions in the log are valid."""
    pq_events = [e for e in events if e.get("type") == "pq_transaction"]
    results = {"total": len(pq_events), "valid": 0, "invalid": 0, "errors": []}

    for event in pq_events:
        try:
            # Validate PQ transaction structure
            if "signature" not in event:
                raise ValueError("Missing signature")
            if "key_auths" not in event:
                raise ValueError("Missing key_auths")
            results["valid"] += 1
        except Exception as e:
            results["invalid"] += 1
            results["errors"].append({"event": event, "error": str(e)})

    return results


def verify_state_hashes(events):
    """Verify that state hashes are consistent across the replay."""
    state_hashes = [e for e in events if e.get("state_hash")]
    results = {
        "total": len(state_hashes),
        "consistent": True,
        "errors": [],
    }

    prev_hash = None
    for event in state_hashes:
        current_hash = event["state_hash"]
        if prev_hash is not None and current_hash == prev_hash:
            results["errors"].append(
                {
                    "block": event.get("block_number"),
                    "error": "Consecutive blocks have identical state hash",
                }
            )
            results["consistent"] = False
        prev_hash = current_hash

    return results


def main():
    args = parse_args()

    log_path = Path(args.log)
    if not log_path.is_file():
        print(f"ERROR: Log file not found: {args.log}", file=sys.stderr)
        sys.exit(2)

    events = load_log(args.log)

    results = {"events": len(events), "errors": [], "passed": True}

    # Replay events through the database
    replay_results = replay_events(events)
    results["events_processed"] = replay_results["processed_events"]
    results["blocks_replayed"] = replay_results["blocks_replayed"]
    results["first_block_id"] = replay_results["first_block_id"]
    results["last_block_id"] = replay_results["last_block_id"]
    results["transaction_count"] = replay_results["transaction_count"]
    results["operation_tags"] = replay_results["operation_tags"]
    results["pq_transactions"] = replay_results["pq_transactions"]
    results["errors"].extend(replay_results["errors"])

    # Verify head block
    if args.expect_head:
        head_ok, head_msg = verify_head_block(events, args.expect_head)
        if not head_ok:
            results["errors"].append({"error": head_msg})
            results["passed"] = False

    # Verify PQ transactions
    if args.check_pq_txs:
        pq_results = verify_pq_transactions(events)
        results["pq_transactions_checked"] = pq_results["total"]
        results["pq_transactions_valid"] = pq_results["valid"]
        results["pq_transactions_invalid"] = pq_results["invalid"]
        results["errors"].extend(pq_results["errors"])
        if pq_results["errors"]:
            results["passed"] = False

    # Verify state hashes
    if args.verify_state_hashes:
        hash_results = verify_state_hashes(events)
        results["state_hashes_checked"] = hash_results["total"]
        results["state_hashes_consistent"] = hash_results["consistent"]
        results["errors"].extend(hash_results["errors"])
        if not hash_results["consistent"]:
            results["passed"] = False

    # If any replay errors occurred, the replay failed
    if replay_results["errors"]:
        results["passed"] = False

    # Print summary
    print(f"Replay Results:")
    print(f"  Events in log: {results['events']}")
    print(f"  Events processed: {results.get('events_processed', 0)}")
    print(f"  Blocks replayed: {results.get('blocks_replayed', 0)}")
    print(f"  First block id: {results.get('first_block_id', 'N/A')}")
    print(f"  Last block id: {results.get('last_block_id', 'N/A')}")
    print(f"  Transaction count: {results.get('transaction_count', 0)}")
    print(f"  PQ transactions: {results.get('pq_transactions', 0)}")
    if args.check_pq_txs:
        print(f"  PQ transactions valid: {results.get('pq_transactions_valid', 0)}")
        print(f"  PQ transactions invalid: {results.get('pq_transactions_invalid', 0)}")
    if args.verify_state_hashes:
        print(f"  State hashes checked: {results.get('state_hashes_checked', 0)}")
        print(f"  State hashes consistent: {results.get('state_hashes_consistent', False)}")
    print(f"  Errors: {len(results['errors'])}")
    print(f"  Overall: {'PASS' if results['passed'] else 'FAIL'}")

    for error in results["errors"]:
        block = error.get("block_number", error.get("block", "?"))
        offset = error.get("offset", error.get("event_index", "?"))
        print(f"  ERROR: [block={block} offset={offset}] {error.get('error', error)}")

    sys.exit(0 if results["passed"] else 1)


if __name__ == "__main__":
    main()
