#!/usr/bin/env python3
"""Audit consensus hash call sites for weak hash families.

Scans libraries/chain, libraries/protocol, and libraries/fc/src/crypto for
sha1, sha224, and ripemd160 call sites. Each call site must be on the allow
list with a justification (block id, checksum, or legacy compatibility).

Exit codes:
    0  All call sites are on the allow list
    1  Unaudited call sites found
    2  Usage error
"""

import re
import sys
from pathlib import Path

# Allow list: (file, line_reason) -> justification
# These are legacy compatibility uses that cannot be changed without breaking
# consensus or historical replay.
ALLOW_LIST = {
    # Block IDs use ripemd160 (historical, cannot change)
    "libraries/chain/include/graphene/chain/types.hpp": "block_id_type = fc::ripemd160 (legacy, consensus-critical)",
    "libraries/chain/include/graphene/chain/block.hpp": "block_id uses ripemd160 (legacy, consensus-critical)",
    # Checksums use sha1/sha224/ripemd160 (legacy, cannot change)
    "libraries/fc/include/fc/crypto/sha1.hpp": "SHA-1 used for legacy checksums (consensus-critical)",
    "libraries/fc/include/fc/crypto/sha224.hpp": "SHA-224 used for legacy checksums (consensus-critical)",
    "libraries/fc/include/fc/crypto/ripemd160.hpp": "RIPEMD-160 used for legacy checksums (consensus-critical)",
    # fc internal crypto implementations
    "libraries/fc/src/crypto/sha1.cpp": "SHA-1 implementation (legacy, consensus-critical)",
    "libraries/fc/src/crypto/sha224.cpp": "SHA-224 implementation (legacy, consensus-critical)",
    "libraries/fc/src/crypto/ripemd160.cpp": "RIPEMD-160 implementation (legacy, consensus-critical)",
    "libraries/fc/src/crypto/hash160.cpp": "RIPEMD-160 + SHA-256 for hash160 (legacy, consensus-critical)",
    # HTLC preimage hash uses sha1 type check (legacy, consensus-critical)
    "libraries/chain/htlc_evaluator.cpp:62": "sha1 type check for HTLC preimage hash (legacy, consensus-critical)",
}


def find_weak_hash_calls( root: Path ) -> list[tuple[str, int, str]]:
    """Find sha1, sha224, ripemd160 call sites that need auditing."""
    findings = []
    patterns = [
        (re.compile(r'\bsha1\b', re.IGNORECASE), "sha1"),
        (re.compile(r'\bsha224\b', re.IGNORECASE), "sha224"),
        (re.compile(r'\bripemd160\b', re.IGNORECASE), "ripemd160"),
    ]

    for cpp_file in root.rglob("*.cpp"):
        rel = str(cpp_file.relative_to(root.parent))
        if rel.startswith(("libraries/chain/") or rel.startswith("libraries/protocol/") or rel.startswith("libraries/fc/src/crypto/")):
            try:
                content = cpp_file.read_text()
            except Exception:
                continue
            for i, line in enumerate(content.splitlines(), 1):
                for pattern, name in patterns:
                    if pattern.search(line):
                        # Skip comments and include lines
                        stripped = line.strip()
                        if stripped.startswith("//") or stripped.startswith("#include"):
                            continue
                        findings.append((rel, i, stripped[:80]))

    return findings


def main() -> int:
    root = Path("libraries")
    if not root.exists():
        root = Path("repos/bitshares-core/libraries")
    if not root.exists():
        print("audit_consensus_hashes: cannot find libraries directory", file=sys.stderr)
        return 2

    findings = find_weak_hash_calls(root)

    unaudited = []
    for file, line, snippet in findings:
        key = f"{file}:{line}"
        if key not in ALLOW_LIST:
            unaudited.append((file, line, snippet))

    if unaudited:
        print("audit_consensus_hashes: UNAUDITED weak hash call sites found:")
        for file, line, snippet in unaudited:
            print(f"  {file}:{line}: {snippet}")
        print()
        print("Add each to the allow list in tooling/audit_consensus_hashes.py")
        print("with a justification (block id, checksum, or legacy compatibility).")
        return 1

    print(f"audit_consensus_hashes: OK — {len(findings)} call sites, all on allow list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
