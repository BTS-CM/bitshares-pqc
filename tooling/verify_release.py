#!/usr/bin/env python3
"""
verify_release.py — WP-C7: Dual LMS + ML-DSA-87 release signature verification.

Verifies release artifacts signed by release_sign.py. Validates both the
classical LMS (RFC 8554 / SP 800-208) and the post-quantum ML-DSA-87 (FIPS 204)
signatures, plus the artifact digest bindings (SHA-256 and SHA-384).

Usage:
    python3 verify_release.py --artifact <file> --dual <file>
        [--lms-key <file>] [--mldsa-key <file>] [--lms-state <dir>]

    python3 verify_release.py --artifacts-dir <dir>
        [--lms-key <file>] [--mldsa-key <file>] [--lms-state <dir>]
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Optional

try:
    from release_sign import (
        sha256_digest,
        sha384_digest,
        load_lms_key,
        load_mldsa_key,
        LmsKeyWrapper,
        MldsaKeyWrapper,
    )
except ImportError:
    print("ERROR: release_sign.py not found on PYTHONPATH", file=sys.stderr)
    sys.exit(2)


def verify_artifact(artifact_path: Path, dual_path: Path,
                    lms_key: Optional[LmsKeyWrapper],
                    mldsa_key: Optional[MldsaKeyWrapper]) -> dict:
    """Verify a dual-signed artifact. Returns a verification report."""
    data = artifact_path.read_bytes()
    dual = json.loads(dual_path.read_text())

    sha256_ok = sha256_digest(data).hex() == dual["sha256"]
    sha384_ok = sha384_digest(data).hex() == dual["sha384"]

    lms_sig = bytes.fromhex(dual["lms_signature"])
    mldsa_sig = bytes.fromhex(dual["mldsa87_signature"])

    # LMS verification uses the public key from the loaded private key.
    lms_ok = False
    if lms_key is not None:
        try:
            lms_ok = lms_key.public_key().verify(data, lms_sig)
        except Exception:
            lms_ok = False

    # ML-DSA-87 verification uses liboqs-python with the public key bytes.
    mldsa_ok = False
    if mldsa_key is not None:
        try:
            import oqs
            sig = oqs.Signature("ML-DSA-87", mldsa_key._private_key)
            mldsa_ok = sig.verify(data, mldsa_sig, mldsa_key.public_key())
        except Exception:
            mldsa_ok = False

    dual_valid = sha256_ok and sha384_ok and lms_ok and mldsa_ok

    return {
        "artifact": artifact_path.name,
        "sha256_ok": sha256_ok,
        "sha384_ok": sha384_ok,
        "lms_verified": lms_ok,
        "mldsa87_verified": mldsa_ok,
        "dual_valid": dual_valid,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="WP-C7: Verify dual LMS + ML-DSA-87 release signatures"
    )
    parser.add_argument(
        "--artifact", action="append", required=False,
        help="Release artifact to verify (repeatable)"
    )
    parser.add_argument(
        "--dual", action="append", required=False,
        help="Dual signature JSON file to verify against (repeatable, pairs with --artifact)"
    )
    parser.add_argument(
        "--artifacts-dir", default=None,
        help="Directory containing .dual.json files and their artifacts to verify"
    )
    parser.add_argument(
        "--lms-key", default=None,
        help="LMS private key file (public key used for verification)"
    )
    parser.add_argument(
        "--mldsa-key", default=None,
        help="ML-DSA-87 private key file (public key used for verification)"
    )
    parser.add_argument(
        "--lms-state", default=None,
        help="LMS key state directory (tracks used signatures)"
    )
    args = parser.parse_args()

    lms_key = load_lms_key(args.lms_key, args.lms_state)
    mldsa_key = load_mldsa_key(args.mldsa_key)

    results = []

    if args.artifacts_dir:
        artifacts_dir = Path(args.artifacts_dir)
        if not artifacts_dir.is_dir():
            print(f"ERROR: not a directory: {artifacts_dir}", file=sys.stderr)
            return 1
        for dual_path in sorted(artifacts_dir.glob("*.dual.json")):
            artifact_name = dual_path.name[: -len(".dual.json")]
            artifact_path = artifacts_dir / artifact_name
            if not artifact_path.exists():
                print(f"ERROR: artifact not found for {dual_path.name}: {artifact_path}", file=sys.stderr)
                return 1
            results.append(
                verify_artifact(artifact_path, dual_path, lms_key, mldsa_key)
            )
    else:
        artifacts = args.artifact or []
        duals = args.dual or []
        if len(artifacts) != len(duals):
            print("ERROR: --artifact and --dual must be provided in equal counts", file=sys.stderr)
            return 1
        for artifact_str, dual_str in zip(artifacts, duals):
            artifact_path = Path(artifact_str)
            dual_path = Path(dual_str)
            if not artifact_path.exists():
                print(f"ERROR: artifact not found: {artifact_path}", file=sys.stderr)
                return 1
            if not dual_path.exists():
                print(f"ERROR: dual signature not found: {dual_path}", file=sys.stderr)
                return 1
            results.append(
                verify_artifact(artifact_path, dual_path, lms_key, mldsa_key)
            )

    print(json.dumps(results, indent=2))

    # Exit non-zero if any verification failed
    if not all(r.get("dual_valid", False) for r in results):
        print("ERROR: one or more dual signatures failed verification", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
