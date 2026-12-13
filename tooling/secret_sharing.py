#!/usr/bin/env python3
"""Shamir secret sharing over GF(256) for release-key recovery.

The release signing token PIN is 32 random bytes. It is split 3-of-5 and
handed to release engineers. Reconstructing it needs any three shares.
Fewer than three shares reveal no information about the secret.

Share layout (binary):

    offset  size  field
    0       4     magic "BTS1"
    4       1     threshold, 2..255
    5       1     share index, 1..255
    6       N     one GF(256) value per secret byte

Polynomial arithmetic uses the AES field, polynomial 0x11B, with 0x03 as
the generator. Every byte of the secret gets an independent random
polynomial of degree ``threshold - 1``. The share value is the polynomial
evaluated at the share index. Reconstruction evaluates the Lagrange
interpolation at x = 0.

This is a standard construction, but it is still a cryptographic
primitive. An independent review is tracked in FIXME.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path
from typing import Iterable, Optional, Sequence

SHARE_MAGIC = b"BTS1"
_POLY = 0x11B


class SecretSharingError(ValueError):
    """Invalid share material or parameters."""


class InsufficientShares(SecretSharingError):
    """Fewer shares than the threshold."""


def _build_tables() -> tuple[list[int], list[int]]:
    exp = [0] * 512
    log = [0] * 256
    value = 1
    for power in range(255):
        exp[power] = value
        log[value] = power
        # Multiply by the generator 0x03. Doubling is multiplication by x,
        # and XOR with the original value adds one, so this is 3 * value.
        doubled = value << 1
        if doubled & 0x100:
            doubled ^= _POLY
        value = doubled ^ value
    for power in range(255, 512):
        exp[power] = exp[power - 255]
    return exp, log


_EXP, _LOG = _build_tables()


def gf_mul(a: int, b: int) -> int:
    """Multiply two field elements."""
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def gf_div(a: int, b: int) -> int:
    """Divide two field elements. ``b`` must be non-zero."""
    if b == 0:
        raise ZeroDivisionError("division by zero in GF(256)")
    if a == 0:
        return 0
    return _EXP[(_LOG[a] - _LOG[b]) % 255]


def gf_pow(a: int, power: int) -> int:
    """Raise a field element to a non-negative power."""
    if power == 0:
        return 1
    if a == 0:
        return 0
    return _EXP[(_LOG[a] * power) % 255]


def _evaluate(coefficients: Sequence[int], x: int) -> int:
    """Evaluate a polynomial with Horner's rule."""
    result = 0
    for coefficient in reversed(coefficients):
        result = gf_mul(result, x) ^ coefficient
    return result


def encode_share(threshold: int, index: int, payload: bytes) -> bytes:
    """Serialize one share."""
    if not 2 <= threshold <= 255:
        raise SecretSharingError("threshold must be between 2 and 255")
    if not 1 <= index <= 255:
        raise SecretSharingError("share index must be between 1 and 255")
    if not payload:
        raise SecretSharingError("share payload cannot be empty")
    return SHARE_MAGIC + bytes((threshold, index)) + payload


def decode_share(blob: bytes) -> tuple[int, int, bytes]:
    """Parse and validate one share."""
    if len(blob) < 7:
        raise SecretSharingError("share is too short")
    if blob[:4] != SHARE_MAGIC:
        raise SecretSharingError("share magic does not match BTS1")
    threshold, index = blob[4], blob[5]
    payload = blob[6:]
    if threshold < 2:
        raise SecretSharingError("share threshold must be at least 2")
    if index == 0:
        raise SecretSharingError("share index 0 is reserved for the secret")
    if not payload:
        raise SecretSharingError("share payload cannot be empty")
    return threshold, index, payload


def split_secret(secret: bytes, threshold: int, shares: int,
                 rng: Optional[object] = None) -> list[bytes]:
    """Split ``secret`` into ``shares`` shares with the given threshold.

    ``rng`` only exists for deterministic tests. Production callers leave it
    unset and receive ``secrets.SystemRandom``.
    """
    if not secret:
        raise SecretSharingError("secret cannot be empty")
    if not 2 <= threshold <= 255:
        raise SecretSharingError("threshold must be between 2 and 255")
    if not threshold <= shares <= 255:
        raise SecretSharingError("shares must be between threshold and 255")
    random_source = rng or secrets.SystemRandom()

    # One independent random polynomial per secret byte. The constant term
    # is the secret byte, so evaluating at x = 0 returns the secret.
    polynomials = []
    for byte in secret:
        coefficients = [byte]
        coefficients.extend(
            int(random_source.randrange(256)) for _ in range(threshold - 1)
        )
        polynomials.append(coefficients)

    encoded = []
    for index in range(1, shares + 1):
        payload = bytes(_evaluate(poly, index) for poly in polynomials)
        encoded.append(encode_share(threshold, index, payload))
    return encoded


def combine_shares(shares: Iterable[bytes]) -> bytes:
    """Reconstruct the secret from at least ``threshold`` shares."""
    parsed = [decode_share(blob) for blob in shares]
    if not parsed:
        raise InsufficientShares("no shares supplied")
    thresholds = {threshold for threshold, _, _ in parsed}
    if len(thresholds) != 1:
        raise SecretSharingError("shares disagree on the threshold")
    threshold = thresholds.pop()
    if len(parsed) < threshold:
        raise InsufficientShares(
            f"need {threshold} shares, received {len(parsed)}"
        )
    lengths = {len(payload) for _, _, payload in parsed}
    if len(lengths) != 1:
        raise SecretSharingError("shares disagree on the secret length")
    indices = [index for _, index, _ in parsed]
    if len(set(indices)) != len(indices):
        raise SecretSharingError("duplicate share index")

    secret = bytearray(lengths.pop())
    for position in range(len(secret)):
        value = 0
        for _, index_j, payload_j in parsed:
            numerator = 1
            denominator = 1
            for _, index_m, _ in parsed:
                if index_m == index_j:
                    continue
                # In GF(2^8) subtraction is XOR, so x_m - x_j is x_m ^ x_j.
                numerator = gf_mul(numerator, index_m)
                denominator = gf_mul(denominator, index_m ^ index_j)
            value ^= gf_mul(payload_j[position], gf_div(numerator, denominator))
        secret[position] = value
    return bytes(secret)


def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Split and combine release secrets with Shamir 3-of-5"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    split_parser = subparsers.add_parser("split")
    split_parser.add_argument("--secret-file", required=True)
    split_parser.add_argument("--threshold", type=int, default=3)
    split_parser.add_argument("--shares", type=int, default=5)
    split_parser.add_argument("--out-dir", required=True)

    combine_parser = subparsers.add_parser("combine")
    combine_parser.add_argument("--share", action="append", required=True)
    combine_parser.add_argument("--out", required=True)

    args = parser.parse_args(argv)

    try:
        if args.command == "split":
            secret = _read_bytes(Path(args.secret_file))
            shares = split_secret(secret, args.threshold, args.shares)
            out_dir = Path(args.out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            records = []
            for index, share in enumerate(shares, start=1):
                path = out_dir / f"share-{index}.bin"
                _write_private(path, share)
                records.append({
                    "index": index,
                    "path": str(path),
                    "sha256": hashlib.sha256(share).hexdigest(),
                })
            print(json.dumps({
                "threshold": args.threshold,
                "shares": args.shares,
                "secret_sha256": hashlib.sha256(secret).hexdigest(),
                "share_files": records,
            }, indent=2))
        else:
            shares = [_read_bytes(Path(path)) for path in args.share]
            secret = combine_shares(shares)
            _write_private(Path(args.out), secret)
            print(json.dumps({
                "shares_used": len(shares),
                "secret_sha256": hashlib.sha256(secret).hexdigest(),
            }, indent=2))
    except (SecretSharingError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
