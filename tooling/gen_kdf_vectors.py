#!/usr/bin/env python3
"""BTS-PQ-1 Task AD-34: Generate cross-language Argon2id KDF test vectors.

Computes deterministic Argon2id wallet-key derivation vectors for the light
and high tiers.  Outputs JSON that C++, Python, and JS can all reproduce:

    prefix = SHA-384(domain_prefix || account)          # 48 bytes
    random = SHA-256(vector_name)[:16]                   # 16 bytes (fixed per vector)
    salt   = SHA-384(prefix || random)[:16]              # 16 bytes
    key    = Argon2id(password, salt, tier_params)       # 32 bytes

The same inputs in C++ (fc::argon2id_derive), Python (cryptography Argon2id),
and JS (argon2id.js) must yield identical keys.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.kdf.argon2 import Argon2id as _Argon2id

# Tier parameters (Spec 7.2).
TIER_PARAMS = {
    "light": {
        "memory_cost": 65536,   # 64 MiB in KiB
        "time_cost": 3,
        "parallelism": 1,
        "length": 32,
        "domain": b"BTS-PQ-LIGHT/v1/",
    },
    "high": {
        "memory_cost": 262144,  # 256 MiB in KiB
        "time_cost": 3,
        "parallelism": 1,
        "length": 32,
        "domain": b"BTS-PQ-HIGH/v1/",
    },
}

SALT_LEN = 16


def sha384(data: bytes) -> bytes:
    return hashlib.sha384(data).digest()


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def account_salt_prefix(account: str, tier: str) -> bytes:
    """SHA-384(domain || account) — 48 bytes."""
    domain = TIER_PARAMS[tier]["domain"]
    return sha384(domain + account.encode("utf-8"))


def make_salt(account: str, tier: str, vector_name: str) -> bytes:
    """Deterministic 16-byte salt: SHA-384(prefix || random)[:16].

    random is fixed per vector so all languages reproduce the same salt.
    """
    prefix = account_salt_prefix(account, tier)
    random_bytes = sha256(vector_name.encode("utf-8"))[:SALT_LEN]
    return sha384(prefix + random_bytes)[:SALT_LEN]


def argon2id_derive(password: str, salt: bytes, tier: str) -> bytes:
    """Derive a 32-byte key with Argon2id using tier parameters."""
    p = TIER_PARAMS[tier]
    kdf = _Argon2id(
        salt=salt,
        length=p["length"],
        iterations=p["time_cost"],
        lanes=p["parallelism"],
        memory_cost=p["memory_cost"],
    )
    return kdf.derive(password.encode("utf-8"))


def build_vectors() -> dict:
    vectors = [
        {
            "name": "light_tier_alice",
            "tier": "light",
            "account": "alice",
            "password": "CorrectHorseBatteryStaple123!",
        },
        {
            "name": "high_tier_bob",
            "tier": "high",
            "account": "bob",
            "password": "sEcUr3P@ssw0rd2026!",
        },
        {
            "name": "light_tier_short_password",
            "tier": "light",
            "account": "carol",
            "password": "weak",
        },
    ]

    result = {
        "algorithm": "Argon2id",
        "description": "Cross-language KDF vectors for BTS-PQ-1 wallet v2 and PQ key derivation",
        "tiers": {
            "light": {
                "memory_kib": TIER_PARAMS["light"]["memory_cost"],
                "time_cost": TIER_PARAMS["light"]["time_cost"],
                "parallelism": TIER_PARAMS["light"]["parallelism"],
                "output_len": TIER_PARAMS["light"]["length"],
                "salt_prefix": TIER_PARAMS["light"]["domain"].decode("ascii"),
            },
            "high": {
                "memory_kib": TIER_PARAMS["high"]["memory_cost"],
                "time_cost": TIER_PARAMS["high"]["time_cost"],
                "parallelism": TIER_PARAMS["high"]["parallelism"],
                "output_len": TIER_PARAMS["high"]["length"],
                "salt_prefix": TIER_PARAMS["high"]["domain"].decode("ascii"),
            },
        },
        "vectors": [],
        "entropy_floor": {
            "high_tier_bits": 80,
            "light_tier_bits": 0,
            "note": "entropy_meets_floor(password, 80) must return true for high-tier candidates",
        },
    }

    for v in vectors:
        salt = make_salt(v["account"], v["tier"], v["name"])
        key = argon2id_derive(v["password"], salt, v["tier"])
        prefix = account_salt_prefix(v["account"], v["tier"])
        result["vectors"].append(
            {
                "name": v["name"],
                "tier": v["tier"],
                "account": v["account"],
                "password": v["password"],
                "salt_hex": salt.hex(),
                "salt_prefix_hex": prefix.hex(),
                "random_hex": sha256(v["name"].encode("utf-8"))[:16].hex(),
                "derived_key_hex": key.hex(),
                "note": "C++, JS, and Python must reproduce this vector from the same inputs",
            }
        )

    return result


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        "docs/working/fixtures/kdf/argon2id_vectors.json"
    )
    data = build_vectors()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Wrote {len(data['vectors'])} vectors to {out}")
    for vec in data["vectors"]:
        print(f"  {vec['name']}: salt={vec['salt_hex']} key={vec['derived_key_hex'][:16]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
