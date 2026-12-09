#!/usr/bin/env python3
"""BTS-PQ-1 ECDSA Canary Verifier.

Verifies the published ECDSA canary signature against the published seed
and public key. If verification fails, secp256k1 is cryptographically
compromised and the pq_emergency_sunset path is justified.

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

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

# --- Published canary data (see docs/BSIP-149-canary.md) ---
SEED_HEX = "756d0298b929630c940450cf9f1ce03c39bdc3f64fd57fcd6ef8e2fab9ae29c0"
MESSAGE = f"BTS-PQ-CANARY/v1:{SEED_HEX}"
SIGNATURE_HEX = "3046022100990c98b64534316ef9c472af76edefca5b76f9baef53d86b153443831ac86957022100c57907696f55eb2b4e9ed737057c22f43bd0ee447888e3fdb2664f637cc3739f"
PUBLIC_KEY_HEX = "042a5292057464b6274bff33a3dec54f70cbf2cb7427a9efd05871ed21a3b50161eab293160c39285117400116001fe0bd66022b79091283dacaef984278409b5b"


def verify_canary() -> bool:
    """Verify the canary signature. Returns True if secp256k1 still holds."""
    message_bytes = MESSAGE.encode("ascii")
    digest = hashlib.sha256(message_bytes).digest()

    public_key = ec.EllipticCurvePublicKey.from_encoded_point(
        ec.SECP256K1(), bytes.fromhex(PUBLIC_KEY_HEX)
    )
    signature = bytes.fromhex(SIGNATURE_HEX)

    try:
        public_key.verify(signature, digest, ec.ECDSA(hashes.SHA256()))
        return True
    except Exception:
        return False


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--fail":
        # Self-test for CI: force a non-zero exit to prove fail-closed behavior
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
