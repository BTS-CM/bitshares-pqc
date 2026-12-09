#!/usr/bin/env python3
"""Tests for pq_canary.py — ECDSA canary verifier."""

import subprocess
import sys

import pytest


def test_canary_verifies_successfully():
    """The published canary signature must verify against the published seed."""
    result = subprocess.run(
        [sys.executable, "tooling/pq_canary.py"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"canary failed: {result.stderr}"
    assert "OK" in result.stdout


def test_canary_fail_forces_exit_one():
    """--fail forces exit 1 to prove fail-closed behavior for CI."""
    result = subprocess.run(
        [sys.executable, "tooling/pq_canary.py", "--fail"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1


def test_canary_signature_verifies_against_published_key():
    """Independently verify the published canary signature using the published public key."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec

    seed_hex = "756d0298b929630c940450cf9f1ce03c39bdc3f64fd57fcd6ef8e2fab9ae29c0"
    message = f"BTS-PQ-CANARY/v1:{seed_hex}".encode()
    digest = hashes.Hash(hashes.SHA256())
    digest.update(message)
    expected_digest = digest.finalize()

    public_key_hex = "042a5292057464b6274bff33a3dec54f70cbf2cb7427a9efd05871ed21a3b50161eab293160c39285117400116001fe0bd66022b79091283dacaef984278409b5b"
    signature_hex = (
        "3046022100990c98b64534316ef9c472af76edefca5b76f9baef53d86b153443831ac86957"
        "022100c57907696f55eb2b4e9ed737057c22f43bd0ee447888e3fdb2664f637cc3739f"
    )

    public_key = ec.EllipticCurvePublicKey.from_encoded_point(
        ec.SECP256K1(), bytes.fromhex(public_key_hex)
    )
    signature = bytes.fromhex(signature_hex)

    # This must not raise — the canary verifies
    public_key.verify(signature, expected_digest, ec.ECDSA(hashes.SHA256()))
