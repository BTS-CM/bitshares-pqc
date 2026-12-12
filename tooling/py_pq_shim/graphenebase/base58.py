# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.base58`` stand-in for offline PQ unit tests.

Bitcoin-alphabet base58. ``base58encode`` accepts a hex string and returns
base58 text; ``base58decode`` accepts base58 text and returns a hex string.
Leading zero bytes map to leading ``1`` characters, matching graphenebase.
"""

from __future__ import annotations

from binascii import hexlify, unhexlify

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_INDEX = {c: i for i, c in enumerate(ALPHABET)}


def base58encode(data) -> str:
    if isinstance(data, str):
        raw = unhexlify(data)
    else:
        raw = bytes(data)
    n = int.from_bytes(raw, "big")
    out = []
    while n > 0:
        n, rem = divmod(n, 58)
        out.append(ALPHABET[rem])
    pad = 0
    for byte in raw:
        if byte == 0:
            pad += 1
        else:
            break
    return "1" * pad + "".join(reversed(out))


def base58decode(text: str) -> str:
    n = 0
    for ch in text:
        if ch not in _INDEX:
            raise ValueError("invalid base58 character %r" % (ch,))
        n = n * 58 + _INDEX[ch]
    pad = 0
    for ch in text:
        if ch == "1":
            pad += 1
        else:
            break
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return hexlify(b"\x00" * pad + body).decode("ascii")
