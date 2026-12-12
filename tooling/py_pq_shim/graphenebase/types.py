# -*- coding: utf-8 -*-
"""Minimal ``graphenebase.types`` stand-in for offline PQ unit tests.

Only the symbols that ``bitsharesbase.pq.variants`` imports are provided.
This shim exists because the real ``graphenelib`` package is unavailable in
the build environment; it is NOT a replacement for production code.
"""

from __future__ import annotations

import struct


def varint(n: int) -> bytes:
    """Encode a non-negative integer as an unsigned LEB128 varint."""
    if n < 0:
        raise ValueError("varint requires a non-negative integer")
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def varintdecode(data: bytes) -> int:
    result = 0
    shift = 0
    for byte in data:
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result
        shift += 7
    raise ValueError("truncated varint")


def uint16(n: int) -> bytes:
    return struct.pack("<H", n)


def uint32(n: int) -> bytes:
    return struct.pack("<I", n)


def uint64(n: int) -> bytes:
    return struct.pack("<Q", n)
