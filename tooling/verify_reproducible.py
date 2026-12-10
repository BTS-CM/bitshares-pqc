#!/usr/bin/env python3
"""
verify_reproducible.py — Verify reproducible builds by comparing artifact hashes.

Usage:
    python3 verify_reproducible.py --build1 <dir> --build2 <dir>
    python3 verify_reproducible.py --manifest <manifest.json>
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict, List


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def get_artifact_hashes(build_dir: Path) -> Dict[str, str]:
    """Get hashes of key build artifacts."""
    artifacts = [
        'programs/witness_node/witness_node',
        'programs/cli_wallet/cli_wallet',
        'programs/js_operation_serializer/js_operation_serializer',
    ]
    hashes = {}
    for artifact in artifacts:
        path = build_dir / artifact
        if path.exists():
            hashes[artifact] = sha256_file(path)
        else:
            hashes[artifact] = 'MISSING'
    return hashes


def compare_builds(build1: Path, build2: Path) -> bool:
    """Compare two build directories for reproducibility."""
    print(f"Comparing builds:")
    print(f"  Build 1: {build1}")
    print(f"  Build 2: {build2}")
    print()

    hashes1 = get_artifact_hashes(build1)
    hashes2 = get_artifact_hashes(build2)

    all_match = True
    for artifact in hashes1:
        h1 = hashes1[artifact]
        h2 = hashes2.get(artifact, 'MISSING')
        match = h1 == h2
        status = "✓" if match else "✗"
        print(f"  {status} {artifact}: {h1[:16]}... == {h2[:16]}..." if match else f"  {status} {artifact}: MISMATCH")
        if not match:
            all_match = False

    print()
    if all_match:
        print("✓ All artifacts match - BUILD IS REPRODUCIBLE")
    else:
        print("✗ Artifacts differ - BUILD IS NOT REPRODUCIBLE")

    return all_match


def verify_manifest(manifest_path: Path) -> bool:
    """Verify a build manifest against current build."""
    with open(manifest_path) as f:
        manifest = json.load(f)

    build_dir = Path(manifest.get('build_dir', '.'))
    expected = manifest.get('artifacts', {})

    print(f"Verifying build against manifest: {manifest_path}")
    print(f"Build directory: {build_dir}")
    print()

    hashes = get_artifact_hashes(build_dir)
    all_match = True

    for artifact, expected_hash in expected.items():
        actual_hash = hashes.get(artifact, 'MISSING')
        match = actual_hash == expected_hash
        status = "✓" if match else "✗"
        print(f"  {status} {artifact}: {actual_hash[:16]}... (expected {expected_hash[:16]}...)")
        if not match:
            all_match = False

    print()
    if all_match:
        print("✓ All artifacts match manifest")
    else:
        print("✗ One or more artifacts differ from manifest")

    return all_match


def main() -> int:
    parser = argparse.ArgumentParser(description='Verify reproducible builds')
    parser.add_argument('--build1', type=Path, help='First build directory')
    parser.add_argument('--build2', type=Path, help='Second build directory')
    parser.add_argument('--manifest', type=Path, help='Build manifest JSON file')
    parser.add_argument('--output-manifest', type=Path, help='Generate manifest for current build')

    args = parser.parse_args()

    if args.manifest:
        return 0 if verify_manifest(args.manifest) else 1

    if args.build1 and args.build2:
        return 0 if compare_builds(args.build1, args.build2) else 1

    if args.output_manifest:
        # Generate manifest for current build
        build_dir = Path('.')
        hashes = get_artifact_hashes(build_dir)
        manifest = {
            'build_dir': str(build_dir.absolute()),
            'artifacts': hashes,
            'timestamp': os.environ.get('BUILD_TIMESTAMP', ''),
        }
        with open(args.output_manifest, 'w') as f:
            json.dump(manifest, f, indent=2)
        print(f"Generated manifest: {args.output_manifest}")
        return 0

    parser.print_help()
    return 1


if __name__ == '__main__':
    sys.exit(main())