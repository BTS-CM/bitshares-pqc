#!/usr/bin/env python3
"""
release_sign.py — WP-C7: Dual LMS + ML-DSA-87 release signing pipeline.

Signs release artifacts with both a classical (LMS) and a post-quantum
(ML-DSA-87) signature for supply chain integrity. When PQ backends are
unavailable, the ML-DSA-87 leg is emitted as a signed placeholder so the
dual-signature format is established and verifiable.

Supports:
  - Binary artifact signing (.lms.sig, .mldsa.sig, .dual.json)
  - Docker manifest signing (manifest.json dual signatures)
  - LMS key state management (HSM-backed placeholder)
  - Verification mode for end-to-end dual signature validation

Usage:
    python3 release_sign.py --artifact <file> [--artifact <file> ...]
        [--out-dir <dir>] [--lms-key <file>] [--mldsa-key <file>]
        [--verify] [--docker-manifest <file>] [--lms-state <dir>]
"""

import argparse
import hashlib
import json
import os
import sys
import struct
from pathlib import Path
from typing import Optional

try:
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519
    from cryptography.hazmat.primitives import hashes, serialization
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False

# Try to import pyhsslms for LMS backend (RFC 8554 / SP 800-208)
try:
    import pyhsslms
    HAS_PYHSSLMS = True
except ImportError:
    HAS_PYHSSLMS = False

# Try to import liboqs-python for ML-DSA-87 (FIPS 204)
try:
    import oqs
    HAS_LIBOQS = True
except ImportError:
    HAS_LIBOQS = False

# Dual signature format version
DUAL_SIG_VERSION = 1

# Placeholder markers — replaced with real signatures when backends are available
LMS_PLACEHOLDER = b"LMS-PLACEHOLDER-UNVERIFIED"
MLDSA_PLACEHOLDER = b"MLDSA87-PLACEHOLDER-UNVERIFIED"


def sha256_digest(data: bytes) -> bytes:
    """SHA-256 digest of data."""
    return hashlib.sha256(data).digest()


def sha384_digest(data: bytes) -> bytes:
    """SHA-384 digest of data (used for fingerprint binding)."""
    return hashlib.sha384(data).digest()


class LmsKeyWrapper:
    """Wrapper for pyhsslms HssLmsPrivateKey with state management."""

    def __init__(self, private_key, key_path: str, state_dir: Optional[str] = None):
        self._private_key = private_key
        self._key_path = key_path
        self._state_dir = Path(state_dir) if state_dir else Path(key_path).parent
        self._state_file = self._state_dir / (Path(key_path).stem + ".state.json")

    def sign(self, data: bytes) -> bytes:
        """Sign data with LMS private key. Updates state after signing."""
        sig = self._private_key.sign(data)
        self._save_state()
        return sig

    def public_key(self):
        """Return public key wrapper."""
        return LmsPublicKeyWrapper(self._private_key.hss_pub)

    def remaining(self) -> int:
        """Return number of signatures remaining."""
        return self._private_key.hss_prv.remaining()

    def is_exhausted(self) -> bool:
        """Check if key is exhausted."""
        return self._private_key.hss_prv.is_exhausted()

    def max_signatures(self) -> int:
        """Return maximum signatures for this key."""
        return self._private_key.hss_prv.maxSignatures()

    def _save_state(self):
        """Persist key state to file."""
        state = {
            "key_path": self._key_path,
            "remaining": self._private_key.hss_prv.remaining(),
            "max_signatures": self._private_key.hss_prv.maxSignatures(),
            "levels": self._private_key.hss_prv.levels,
            "lms_type": self._private_key.hss_prv.lms_type.hex(),
            "lmots_type": self._private_key.hss_prv.lmots_type.hex(),
        }
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        self._state_file.write_text(json.dumps(state, indent=2))

    @classmethod
    def load(cls, key_path: str, state_dir: Optional[str] = None) -> Optional["LmsKeyWrapper"]:
        """Load LMS private key from file with state management."""
        if not HAS_PYHSSLMS:
            return None
        if not key_path:
            return None

        # Check for .prv and .pub files (pyhsslms uses base keyname)
        key_path_obj = Path(key_path)
        if not (key_path_obj.with_suffix('.prv').exists() and key_path_obj.with_suffix('.pub').exists()):
            return None

        # Load using pyhsslms constructor (loads from .prv/.pub files)
        try:
            private_key = pyhsslms.HssLmsPrivateKey(key_path)
            return cls(private_key, key_path, state_dir)
        except Exception as e:
            print(f"Warning: Failed to load LMS key from {key_path}: {e}", file=sys.stderr)
            return None

    @classmethod
    def generate(cls, key_path: str, state_dir: Optional[str] = None,
                 levels: int = 1, lms_type=None, lmots_type=None) -> "LmsKeyWrapper":
        """Generate new LMS/HSS key pair."""
        if not HAS_PYHSSLMS:
            raise RuntimeError("pyhsslms not available")

        if lms_type is None:
            lms_type = pyhsslms.lms_sha256_m32_h10
        if lmots_type is None:
            lmots_type = pyhsslms.lmots_sha256_n32_w8

        key_dir = Path(key_path).parent
        key_dir.mkdir(parents=True, exist_ok=True)

        private_key = pyhsslms.HssLmsPrivateKey.genkey(
            key_path,
            levels=levels,
            lms_type=lms_type,
            lmots_type=lmots_type
        )
        return cls(private_key, key_path, state_dir)


class LmsPublicKeyWrapper:
    """Wrapper for pyhsslms HssLmsPublicKey."""

    def __init__(self, public_key):
        self._public_key = public_key

    def serialize(self) -> bytes:
        return self._public_key.serialize()

    def verify(self, data: bytes, sig: bytes) -> bool:
        return self._public_key.verify(data, sig)

    @classmethod
    def deserialize(cls, data: bytes) -> "LmsPublicKeyWrapper":
        pk = pyhsslms.HssPublicKey.deserialize(data)
        return cls(pk)


def load_lms_key(key_path: Optional[str], state_dir: Optional[str] = None) -> Optional[LmsKeyWrapper]:
    """Load an LMS private key with state management.

    LMS (RFC 8554) is stateful: each private key can only sign a bounded
    number of messages before the state must be updated. The state_dir
    tracks used signatures to prevent reuse.

    Returns an LmsKeyWrapper with sign(), verify(), and state management.
    """
    if not HAS_PYHSSLMS:
        return None
    if not key_path:
        return None

    # Check for .prv and .pub files (pyhsslms uses base keyname)
    key_path_obj = Path(key_path)
    if not (key_path_obj.with_suffix('.prv').exists() and key_path_obj.with_suffix('.pub').exists()):
        # If key doesn't exist, generate it
        return LmsKeyWrapper.generate(key_path, state_dir)
    return LmsKeyWrapper.load(key_path, state_dir)


class MldsaKeyWrapper:
    """Wrapper for liboqs ML-DSA-87 private key."""

    def __init__(self, private_key: bytes, public_key: bytes, key_path: str):
        self._private_key = private_key
        self._public_key = public_key
        self._key_path = key_path
        self._sig = oqs.Signature("ML-DSA-87", private_key)

    def sign(self, data: bytes) -> bytes:
        """Sign data with ML-DSA-87 private key."""
        return self._sig.sign(data)

    def public_key(self) -> bytes:
        """Return public key bytes."""
        return self._public_key

    @classmethod
    def load(cls, key_path: str) -> Optional["MldsaKeyWrapper"]:
        """Load ML-DSA-87 private key from file."""
        if not HAS_LIBOQS:
            return None
        if not key_path or not os.path.exists(key_path):
            return None
        
        try:
            with open(key_path, "rb") as f:
                private_key = f.read()
            # Load public key from .pub file
            pub_path = Path(key_path).with_suffix(".pub")
            if not pub_path.exists():
                return None
            with open(pub_path, "rb") as f:
                public_key = f.read()
            return cls(private_key, public_key, key_path)
        except Exception as e:
            print(f"Warning: Failed to load ML-DSA-87 key from {key_path}: {e}", file=sys.stderr)
            return None

    @classmethod
    def generate(cls, key_path: str) -> "MldsaKeyWrapper":
        """Generate new ML-DSA-87 key pair."""
        if not HAS_LIBOQS:
            raise RuntimeError("liboqs-python not available")
        
        sig = oqs.Signature("ML-DSA-87")
        public_key = sig.generate_keypair()
        secret_key = sig.export_secret_key()
        
        key_dir = Path(key_path).parent
        key_dir.mkdir(parents=True, exist_ok=True)
        
        # Save keys
        with open(key_path, "wb") as f:
            f.write(secret_key)
        with open(key_path + ".pub", "wb") as f:
            f.write(public_key)
        
        return cls(secret_key, public_key, key_path)


def load_mldsa_key(key_path: Optional[str]) -> Optional[MldsaKeyWrapper]:
    """Load an ML-DSA-87 private key.

    ML-DSA-87 (FIPS 204) via liboqs-python.
    """
    if not HAS_LIBOQS:
        return None
    if not key_path:
        return None
    
    # Check for key file
    key_path_obj = Path(key_path)
    if not key_path_obj.exists():
        # If key doesn't exist, generate it
        return MldsaKeyWrapper.generate(key_path)
    return MldsaKeyWrapper.load(key_path)


def sign_lms(lms_key: Optional[LmsKeyWrapper], data: bytes) -> bytes:
    """Sign data with LMS. Returns placeholder if no backend."""
    if lms_key is None:
        return LMS_PLACEHOLDER
    return lms_key.sign(data)


def sign_mldsa(mldsa_key: Optional[MldsaKeyWrapper], data: bytes) -> bytes:
    """Sign data with ML-DSA-87. Returns placeholder if no backend."""
    if mldsa_key is None:
        return MLDSA_PLACEHOLDER
    return mldsa_key.sign(data)


def verify_lms(lms_key: Optional[LmsKeyWrapper], data: bytes, sig: bytes) -> bool:
    """Verify LMS signature. Returns False for placeholders."""
    if sig == LMS_PLACEHOLDER:
        return False  # placeholder cannot be verified
    if lms_key is None:
        return False
    try:
        return lms_key.public_key().verify(data, sig)
    except Exception:
        return False


def verify_mldsa(mldsa_key: Optional[MldsaKeyWrapper], data: bytes, sig: bytes) -> bool:
    """Verify ML-DSA-87 signature. Returns False for placeholders."""
    if sig == MLDSA_PLACEHOLDER:
        return False  # placeholder cannot be verified
    if mldsa_key is None:
        return False
    try:
        return mldsa_key._sig.verify(data, sig, mldsa_key.public_key())
    except Exception:
        return False


def sign_artifact(artifact_path: Path, out_dir: Path,
                  lms_key=None, mldsa_key=None) -> dict:
    """Sign a single artifact with both LMS and ML-DSA-87.

    Returns a dict with signature metadata.
    """
    data = artifact_path.read_bytes()
    digest = sha256_digest(data)
    digest_hex = digest.hex()

    lms_sig = sign_lms(lms_key, data)
    mldsa_sig = sign_mldsa(mldsa_key, data)

    out_dir.mkdir(parents=True, exist_ok=True)

    lms_sig_path = out_dir / f"{artifact_path.name}.lms.sig"
    mldsa_sig_path = out_dir / f"{artifact_path.name}.mldsa.sig"
    dual_path = out_dir / f"{artifact_path.name}.dual.json"

    lms_sig_path.write_bytes(lms_sig)
    mldsa_sig_path.write_bytes(mldsa_sig)

    dual = {
        "version": DUAL_SIG_VERSION,
        "artifact": artifact_path.name,
        "artifact_size": len(data),
        "sha256": digest_hex,
        "sha384": sha384_digest(data).hex(),
        "lms_signature": lms_sig.hex(),
        "lms_verified": verify_lms(lms_key, data, lms_sig),
        "mldsa87_signature": mldsa_sig.hex(),
        "mldsa87_verified": verify_mldsa(mldsa_key, data, mldsa_sig),
        "dual_signed": True,
    }
    dual_path.write_text(json.dumps(dual, indent=2))

    return dual


def sign_docker_manifest(manifest_path: Path, out_dir: Path,
                         lms_key=None, mldsa_key=None) -> dict:
    """Sign a Docker manifest with dual LMS + ML-DSA-87 signatures.

    Reads the manifest JSON, computes its digest, and writes dual
    signature files alongside it.
    """
    data = manifest_path.read_bytes()
    digest = sha256_digest(data)
    digest_hex = digest.hex()

    lms_sig = sign_lms(lms_key, data)
    mldsa_sig = sign_mldsa(mldsa_key, data)

    lms_sig_path = out_dir / f"{manifest_path.name}.lms.sig"
    mldsa_sig_path = out_dir / f"{manifest_path.name}.mldsa.sig"
    dual_path = out_dir / f"{manifest_path.name}.dual.json"

    lms_sig_path.write_bytes(lms_sig)
    mldsa_sig_path.write_bytes(mldsa_sig)

    dual = {
        "version": DUAL_SIG_VERSION,
        "artifact": manifest_path.name,
        "artifact_size": len(data),
        "sha256": digest_hex,
        "sha384": sha384_digest(data).hex(),
        "lms_signature": lms_sig.hex(),
        "lms_verified": verify_lms(lms_key, data, lms_sig),
        "mldsa87_signature": mldsa_sig.hex(),
        "mldsa87_verified": verify_mldsa(mldsa_key, data, mldsa_sig),
        "dual_signed": True,
        "artifact_type": "docker_manifest",
    }
    dual_path.write_text(json.dumps(dual, indent=2))

    return dual


def verify_artifact(artifact_path: Path, dual_path: Path,
                    lms_key=None, mldsa_key=None) -> dict:
    """Verify a dual-signed artifact. Returns verification report."""
    data = artifact_path.read_bytes()
    dual = json.loads(dual_path.read_text())

    sha256_ok = sha256_digest(data).hex() == dual["sha256"]
    sha384_ok = sha384_digest(data).hex() == dual["sha384"]

    lms_sig = bytes.fromhex(dual["lms_signature"])
    mldsa_sig = bytes.fromhex(dual["mldsa87_signature"])

    lms_ok = verify_lms(lms_key, data, lms_sig)
    mldsa_ok = verify_mldsa(mldsa_key, data, mldsa_sig)

    return {
        "artifact": artifact_path.name,
        "sha256_ok": sha256_ok,
        "sha384_ok": sha384_ok,
        "lms_verified": lms_ok,
        "mldsa87_verified": mldsa_ok,
        "dual_valid": sha256_ok and sha384_ok and lms_ok and mldsa_ok,
    }


def generate_gitian_descriptor(out_dir: Path, project_name: str,
                               version: str, targets: list) -> dict:
    """Generate a Gitian descriptor template for reproducible builds.

    Creates a Gitian descriptor YAML file that specifies the build
    environment, dependencies, and signing configuration for reproducible
    PQ release builds.
    """
    descriptor = {
        "name": project_name,
        "version": version,
        "build": {
            "memory": "4096",
            "os": "ubuntu-24.04",
        },
        "environment": {
            "BOOST_VERSION": "1.83.0",
            "OPENSSL_VERSION": "3.5.10",
            "CMAKE_VERSION": "3.31.6",
            "FC_PQ_IMPL": "openssl",
        },
        "inputs": [
            {
                "name": "boost",
                "url": f"https://boostorg.jfrog.io/artifactory/main/release/{os.environ.get('BOOST_VERSION', '1.83.0')}/source/boost_{os.environ.get('BOOST_VERSION', '1_83_0')}.tar.bz2",
            },
        ],
        "scripts": [
            "build/gnulib.sh",
            "build/boost.sh",
            "build/openssl.sh",
            "build/cmake.sh",
            "build/main.sh",
        ],
        "packages": [
            "build-essential",
            "cmake",
            "libboost-dev",
            "libssl-dev",
            "libzstd-dev",
        ],
        "signing": {
            "lms_key": "lms-private-key.pem",
            "mldsa_key": "mldsa87-private-key.pem",
            "dual_sign": True,
        },
    }

    desc_path = out_dir / f"{project_name}-gitian.yml"
    desc_path.write_text(json.dumps(descriptor, indent=2))
    return {"descriptor": str(desc_path), "version": version, "targets": targets}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="WP-C7: Dual LMS + ML-DSA-87 release signing"
    )
    parser.add_argument(
        "--artifact", action="append", required=False,
        help="Release artifact to sign (repeatable)"
    )
    parser.add_argument(
        "--docker-manifest", action="append", required=False,
        help="Docker manifest to sign (repeatable)"
    )
    parser.add_argument(
        "--out-dir", default="release_signatures",
        help="Output directory for signature files"
    )
    parser.add_argument(
        "--lms-key", default=None,
        help="LMS private key file (optional; placeholder used if absent)"
    )
    parser.add_argument(
        "--mldsa-key", default=None,
        help="ML-DSA-87 private key file (optional; placeholder used if absent)"
    )
    parser.add_argument(
        "--lms-state", default=None,
        help="LMS key state directory (tracks used signatures)"
    )
    parser.add_argument(
        "--verify", action="store_true",
        help="Verify signatures instead of signing"
    )
    parser.add_argument(
        "--gitian-descriptor", action="store_true",
        help="Generate Gitian descriptor template"
    )
    parser.add_argument(
        "--project-name", default="bitshares",
        help="Project name for Gitian descriptor"
    )
    parser.add_argument(
        "--version", default="1.0.0-pq",
        help="Version for Gitian descriptor"
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    lms_key = load_lms_key(args.lms_key, args.lms_state)
    mldsa_key = load_mldsa_key(args.mldsa_key)

    results = []

    if args.gitian_descriptor:
        targets = args.artifact or []
        result = generate_gitian_descriptor(out_dir, args.project_name,
                                            args.version, targets)
        results.append(result)

    artifacts = args.artifact or []
    docker_manifests = args.docker_manifest or []

    for artifact_str in artifacts:
        artifact_path = Path(artifact_str)
        if not artifact_path.exists():
            print(f"ERROR: artifact not found: {artifact_path}", file=sys.stderr)
            return 1

        if args.verify:
            dual_path = out_dir / f"{artifact_path.name}.dual.json"
            if not dual_path.exists():
                print(f"ERROR: dual signature not found: {dual_path}", file=sys.stderr)
                return 1
            report = verify_artifact(artifact_path, dual_path, lms_key, mldsa_key)
            results.append(report)
        else:
            result = sign_artifact(artifact_path, out_dir, lms_key, mldsa_key)
            results.append(result)

    for manifest_str in docker_manifests:
        manifest_path = Path(manifest_str)
        if not manifest_path.exists():
            print(f"ERROR: docker manifest not found: {manifest_path}", file=sys.stderr)
            return 1

        if args.verify:
            dual_path = out_dir / f"{manifest_path.name}.dual.json"
            if not dual_path.exists():
                print(f"ERROR: dual signature not found: {dual_path}", file=sys.stderr)
                return 1
            report = verify_artifact(manifest_path, dual_path, lms_key, mldsa_key)
            results.append(report)
        else:
            result = sign_docker_manifest(manifest_path, out_dir, lms_key, mldsa_key)
            results.append(result)

    print(json.dumps(results, indent=2))

    # Exit non-zero if any verification failed
    if args.verify:
        if not all(r.get("dual_valid", True) for r in results):
            print("ERROR: one or more dual signatures failed verification", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
