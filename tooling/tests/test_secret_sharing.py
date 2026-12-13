"""Tests for Shamir secret sharing over GF(256)."""

from __future__ import annotations

import itertools
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import secret_sharing
from secret_sharing import (
    InsufficientShares,
    SecretSharingError,
    combine_shares,
    decode_share,
    gf_mul,
    split_secret,
)


class FixedRandom:
    """Deterministic random source for the known-vector test."""

    def __init__(self, values):
        self.values = list(values)
        self.position = 0

    def randrange(self, limit):
        value = self.values[self.position % len(self.values)]
        self.position += 1
        return value % limit


class TestSecretSharing(unittest.TestCase):

    def test_known_polynomial(self):
        # Secret byte 5, one random coefficient 7, threshold 2. The
        # polynomial is f(x) = 5 ^ 7*x over GF(256).
        shares = split_secret(b"\x05", 2, 3, rng=FixedRandom([7]))
        self.assertEqual(len(shares), 3)
        for index, share in enumerate(shares, start=1):
            threshold, decoded_index, payload = decode_share(share)
            self.assertEqual(threshold, 2)
            self.assertEqual(decoded_index, index)
            expected = 5 ^ gf_mul(7, index)
            self.assertEqual(payload[0], expected)

    def test_every_threshold_subset_reconstructs(self):
        secret = bytes(range(32))
        shares = split_secret(secret, 3, 5)
        for subset in itertools.combinations(shares, 3):
            self.assertEqual(combine_shares(subset), secret)
        # Every larger subset also reconstructs.
        for subset in itertools.combinations(shares, 4):
            self.assertEqual(combine_shares(subset), secret)

    def test_two_shares_are_not_enough(self):
        shares = split_secret(b"secret material", 3, 5)
        with self.assertRaises(InsufficientShares):
            combine_shares(shares[:2])

    def test_duplicate_index_rejected(self):
        shares = split_secret(b"secret", 2, 3)
        with self.assertRaises(SecretSharingError):
            combine_shares([shares[0], shares[0]])

    def test_mixed_thresholds_rejected(self):
        first = split_secret(b"secret", 2, 3)
        second = split_secret(b"secret", 3, 5)
        with self.assertRaises(SecretSharingError):
            combine_shares([first[0], second[1], second[2]])

    def test_wrong_magic_rejected(self):
        share = bytearray(split_secret(b"secret", 2, 3)[0])
        share[0] = ord("X")
        with self.assertRaises(SecretSharingError):
            decode_share(bytes(share))

    def test_empty_secret_rejected(self):
        with self.assertRaises(SecretSharingError):
            split_secret(b"", 2, 3)

    def test_threshold_bounds(self):
        with self.assertRaises(SecretSharingError):
            split_secret(b"x", 1, 3)
        with self.assertRaises(SecretSharingError):
            split_secret(b"x", 4, 3)
        with self.assertRaises(SecretSharingError):
            split_secret(b"x", 2, 256)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            secret_path = base / "secret.bin"
            secret_path.write_bytes(b"\x00\x01\x02\xfe\xff" * 7)
            out_dir = base / "shares"
            self.assertEqual(secret_sharing.main([
                "split", "--secret-file", str(secret_path),
                "--threshold", "3", "--shares", "5",
                "--out-dir", str(out_dir),
            ]), 0)
            shares = sorted(out_dir.glob("share-*.bin"))
            self.assertEqual(len(shares), 5)
            combined = base / "combined.bin"
            self.assertEqual(secret_sharing.main([
                "combine", "--share", str(shares[0]),
                "--share", str(shares[2]), "--share", str(shares[4]),
                "--out", str(combined),
            ]), 0)
            self.assertEqual(combined.read_bytes(), secret_path.read_bytes())
            self.assertEqual(combined.stat().st_mode & 0o777, 0o600)

    def test_split_output_does_not_leak_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            secret_path = base / "secret.bin"
            secret_path.write_bytes(b"do not print me")
            out_dir = base / "shares"
            self.assertEqual(secret_sharing.main([
                "split", "--secret-file", str(secret_path),
                "--out-dir", str(out_dir),
            ]), 0)
            for share in out_dir.glob("share-*.bin"):
                self.assertNotIn(b"do not print me", share.read_bytes())


if __name__ == "__main__":
    unittest.main()
