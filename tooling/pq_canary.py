#!/usr/bin/env python3
"""BTS-PQ-1 ECDSA Canary Verifier.

Verifies the published ECDSA canary signature against the published seed
and public key. If verification fails, secp256k1 is cryptographically
compromised and the pq_emergency_sunset path is justified.

Per BSIP-149:
  seed_hash = SHA-256(CANARY_SEED)
  private_key = regenerate(seed_hash)  (deterministic secp256k1 keygen)
  public_key = private_key.get_public_key()
  signature = private_key.sign(CANARY_MESSAGE)  (deterministic RFC 6979)

Usage:
    python3 tooling/pq_canary.py          # verify canary, exit 0 on success
    python3 tooling/pq_canary.py --check  # same as default
    python3 tooling/pq_canary.py --fail   # force exit 1 (self-test for CI)

Exit codes:
    0  Canary verifies successfully (secp256k1 still holds)
    1  Canary verification failed (classical crypto compromised)
    2  Usage error
"""

import hashlib
import sys

import base58
import ecdsa

# --- Published canary data (see docs/BSIP-149-canary.md) ---
CANARY_SEED = "BTS-PQ-1 Canary Seed: 2026-12-08"
CANARY_MESSAGE = "BTS-PQ-1 ECDSA Canary: The classical curve is broken"
CANARY_PUBLIC_KEY_B58 = "BTS3L2RPzdkr9jwGSDMUxn9f1hhbmWA7uHunURgdgn9GNMmJAgpEkS"
CANARY_SIGNATURE_HEX = "75dd91b7e86828f804519c8651fb2fe722c31ce961836a29e6593074c751e5de1728baa22881c8a822144d7bb0e56f904c24ec3f49d3de1a4a9a3b49829da14e"


def _bts58_decode_pubkey(b58_str: str) -> bytes:
    """Decode a BTS-prefixed base58 public key to raw 33-byte compressed key."""
    prefix = b"BTS"
    if not b58_str.startswith(prefix.decode("ascii")):
        raise ValueError("Public key missing BTS prefix")
    raw = base58.b58decode(b58_str[len(prefix):])
    # raw = [4-byte ripemd160 checksum][33-byte compressed key]
    if len(raw) < 37:
        raise ValueError("Public key too short")
    return raw[4:37]


def verify_canary() -> bool:
    """Verify the canary signature. Returns True if secp256k1 still holds."""
    # Derive the private key from the seed (deterministic keygen)
    seed_hash = hashlib.sha256(CANARY_SEED.encode("ascii")).digest()
    sk = ecdsa.SigningKey.from_string(seed_hash, curve=ecdsa.SECP256k1)

    # Reproduce the public key (compressed, 33 bytes)
    pub_key_bytes = sk.get_verifying_key().to_string("compressed")

    # Verify against the published base58 key
    expected_pub = _bts58_decode_pubkey(CANARY_PUBLIC_KEY_B58)
    if pub_key_bytes != expected_pub:
        return False

    # Sign the message deterministically (RFC 6979)
    sig = sk.sign_deterministic(CANARY_MESSAGE.encode("ascii"), hashfunc=hashlib.sha256,
                  sigencode=ecdsa.util.sigencode_string)

    # Compare with the published signature
    return sig.hex() == CANARY_SIGNATURE_HEX


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--fail":
        sys.stderr.write("pq_canary: --fail forced exit 1\n")
        return 1

    ok = verify_canary()
    if ok:
        print("pq_canary: OK — secp256k1 canary verifies")
        return 0
    else:
        sys.stderr.write("pq_canary: FAILED — secp256k1 canary verification failed\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
