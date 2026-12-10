#!/usr/bin/env python3
"""
state_hash_reference.py — Independent Python reference implementation
of compute_state_hash for cross-language verification (WP-X3 interop).

This implements the exact same canonical state hash algorithm as
database::compute_state_hash() in bitshares-core.
"""

import hashlib
import json
import struct
from typing import List, Dict, Any


def sha256(data: bytes) -> bytes:
    """SHA-256 hash."""
    return hashlib.sha256(data).digest()


def pack_varint(n: int) -> bytes:
    """Pack unsigned varint (BitShares format)."""
    result = bytearray()
    while n >= 0x80:
        result.append((n & 0x7f) | 0x80)
        n >>= 7
    result.append(n)
    return bytes(result)


def pack_string(s: str) -> bytes:
    """Pack string as varint length + bytes."""
    return pack_varint(len(s)) + s.encode('utf-8')


def pack_sha256(digest: bytes) -> bytes:
    """Pack 32-byte SHA-256 digest."""
    return digest


def compute_state_hash(chain_id: bytes,
                       head_block_header: Dict[str, Any],
                       global_parameters: Dict[str, Any],
                       witnesses: List[Dict[str, Any]],
                       committee_members: List[Dict[str, Any]],
                       assets: List[Dict[str, Any]]) -> bytes:
    """
    Compute canonical state hash matching C++ database::compute_state_hash().
    
    Args:
        chain_id: 32-byte chain ID
        head_block_header: Block header dict with previous, timestamp, witness, 
                          transaction_merkle_root, extensions
        global_parameters: Chain parameters dict
        witnesses: List of witness objects with id, signing_key, pq_signing_key
        committee_members: List of committee member objects with id, committee_member_account, vote_id, total_votes
        assets: List of asset objects (top 100 by market cap) with id, precision, options.max_supply
        
    Returns:
        32-byte state hash
    """
    h = hashlib.sha256()
    
    # 1. Hash current head block header (protocol space 1.x.x)
    # block_header: previous (block_id_type), timestamp, witness, transaction_merkle_root, extensions
    h.update(pack_sha256(head_block_header['previous']))
    h.update(struct.pack('<I', head_block_header['timestamp']))
    h.update(pack_sha256(head_block_header['witness']))
    h.update(pack_sha256(head_block_header['transaction_merkle_root']))
    # extensions are hashed as-is (vector of variants)
    for ext in head_block_header.get('extensions', []):
        h.update(pack_varint(len(ext)))  # type
        h.update(ext)  # data
    
    # 2. Hash chain parameters (exact protocol serialization)
    # We hash the parameters that don't change every block
    h.update(pack_string(global_parameters.get('current_fees', '')))
    # Note: immutable_parameters would be hashed here if present
    
    # 3. Hash witness schedule (sorted by vote_id)
    for wit in sorted(witnesses, key=lambda x: x['vote_id']):
        h.update(pack_sha256(wit['id']))
        h.update(pack_sha256(wit['signing_key']))
        if 'pq_signing_key' in wit and wit['pq_signing_key']:
            h.update(pack_sha256(wit['pq_signing_key']))
    
    # 4. Hash committee members (sorted by vote_id)
    for cm in sorted(committee_members, key=lambda x: x['vote_id']):
        h.update(pack_sha256(cm['id']))
        h.update(pack_sha256(cm['committee_member_account']))
        h.update(pack_sha256(cm['vote_id']))
        h.update(struct.pack('<Q', cm['total_votes']))
    
    # 5. Hash active assets (top 100 by market cap)
    for ast in assets[:100]:
        h.update(pack_sha256(ast['id']))
        h.update(struct.pack('<B', ast['precision']))
        h.update(struct.pack('<Q', ast['options']['max_supply']))
    
    # 6. Hash chain ID
    h.update(pack_sha256(chain_id))
    
    return h.digest()


def main():
    """Demo with test vectors."""
    # Example test vector (would be populated from actual chain data)
    test_chain_id = bytes.fromhex("4018d7844c78f6a6c41c6a552b898022310fc5dec06da467ee7905a8dad512c8")
    
    head_block_header = {
        'previous': bytes.fromhex("0000000000000000000000000000000000000000000000000000000000000000"),
        'timestamp': 1431700000,
        'witness': bytes.fromhex("0102000000000000"),
        'transaction_merkle_root': bytes.fromhex("0000000000000000000000000000000000000000000000000000000000000000"),
        'extensions': []
    }
    
    global_parameters = {
        'current_fees': {}
    }
    
    witnesses = [
        {
            'id': bytes.fromhex("0102000000000000"),
            'signing_key': bytes.fromhex("00" * 33),
            'pq_signing_key': None
        }
    ]
    
    committee_members = [
        {
            'id': bytes.fromhex("0103000000000000"),
            'committee_member_account': bytes.fromhex("0102000000000000"),
            'vote_id': bytes.fromhex("0104000000000000"),
            'total_votes': 1000000
        }
    ]
    
    assets = []
    
    state_hash = compute_state_hash(
        test_chain_id,
        head_block_header,
        global_parameters,
        witnesses,
        committee_members,
        assets
    )
    
    print(f"State hash: {state_hash.hex()}")
    return state_hash


if __name__ == '__main__':
    main()