#!/usr/bin/env python3
"""Generate fuzzing corpus for PQ codec types.

Generates valid serialized PQ objects for all 10 codec types:
- ML-DSA-87 public key (tag 0, 2592 bytes)
- ML-DSA-87 signature (tag 0, 4627 bytes)
- ML-DSA-65 public key (tag 1, 1952 bytes) - reserved
- ML-KEM-1024 encapsulation key (tag 1, 1568 bytes)
- ML-KEM-1024 ciphertext (tag 1, 1568 bytes)
- SLH-DSA-128s public key (tag 2, pset 0x00, 33 bytes)
- SLH-DSA-256s public key (tag 2, pset 0x01, 65 bytes)
- SLH-DSA-128s signature (tag 2, pset 0x00, 7856 bytes)
- SLH-DSA-256s signature (tag 2, pset 0x01, 29792 bytes)
- Hybrid signature (tag 3, 4692 bytes)
- pq_public_key_type (variant wrapper)
- pq_signature_type (variant wrapper)

Also generates pq.dict with tag/size constants for libFuzzer.
"""

from __future__ import annotations

import argparse
import hashlib
import secrets
import struct
import sys
from pathlib import Path
from typing import Optional

# Try to import the bitshares PQ crypto backend
try:
    from bitsharesbase.pq.backend import get_backend
    from bitsharesbase.pq.cryptography import CryptographyBackend
    from bitsharesbase.pq.variants import (
        KEY_TYPE_MLDSA_87, KEY_TYPE_MLDSA_65, KEY_TYPE_SLH_DSA, KEY_TYPE_SHA256_COMMITMENT,
        PublicKeyVariant, SignatureVariant,
    )
    from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format
    HAVE_BITSHARES = True
except ImportError:
    HAVE_BITSHARES = False

# Fallback: use cryptography directly
try:
    from cryptography.hazmat.primitives.asymmetric import mldsa as _mldsa, mlkem as _mlkem
    from cryptography.hazmat.primitives import hashes as _hashes
    HAVE_CRYPTOGRAPHY = True
except ImportError:
    HAVE_CRYPTOGRAPHY = False

# Try liboqs-python
try:
    import oqs
    HAVE_OQS = True
except ImportError:
    HAVE_OQS = False


# ============================================================
# Constants from BTS-PQ-1 Spec
# ============================================================

# Tag constants
TAG_MLDSA_87 = 0
TAG_MLDSA_65 = 1
TAG_SLH_DSA = 2
TAG_HYBRID = 3
TAG_SHA256_COMMITMENT = 3
TAG_HQC = 4  # reserved
TAG_FN_DSA = 5  # reserved

# Key/Sig sizes (from Spec Appendix F.1/F.3)
ML_DSA_87_PUBLIC_KEY_SIZE = 2592
ML_DSA_87_SECRET_KEY_SIZE = 4896
ML_DSA_87_SIGNATURE_SIZE = 4627
ML_DSA_87_SEED_SIZE = 32

ML_DSA_65_PUBLIC_KEY_SIZE = 1952
ML_DSA_65_SECRET_KEY_SIZE = 4032
ML_DSA_65_SIGNATURE_SIZE = 3309

ML_KEM_1024_ENCAP_KEY_SIZE = 1568
ML_KEM_1024_DECAP_KEY_SIZE = 3168
ML_KEM_1024_CIPHERTEXT_SIZE = 1568
ML_KEM_1024_SHARED_SECRET_SIZE = 32
ML_KEM_1024_SEED_SIZE = 64

SLH_DSA_128S_PUBLIC_KEY_SIZE = 32
SLH_DSA_128S_SECRET_KEY_SIZE = 64
SLH_DSA_128S_SIGNATURE_SIZE = 7856
SLH_DSA_256S_PUBLIC_KEY_SIZE = 64
SLH_DSA_256S_SECRET_KEY_SIZE = 128
SLH_DSA_256S_SIGNATURE_SIZE = 29792

HYBRID_SIGNATURE_SIZE = 4692  # 65 + 4627
HYBRID_COMPACT_SIG_SIZE = 65
HYBRID_MLDSA_SIG_SIZE = 4627

SHA256_COMMITMENT_SIZE = 32

# SLH-DSA parameter sets
SLH_DSA_128S_PSET = 0x00
SLH_DSA_256S_PSET = 0x01

# Base58 prefixes
ML_DSA_87_BASE58_PREFIX = "BTSMLD"
ML_DSA_65_BASE58_PREFIX = "BTSMLD65"
SLH_DSA_BASE58_PREFIX = "BTSLHS"
SHA256_COMMITMENT_BASE58_PREFIX = "BTSCOM"
ML_KEM_1024_BASE58_PREFIX = "BTSKEM"

# PQ format
PQ_FORMAT_LEGACY = "legacy"
PQ_FORMAT_CURRENT = "current"


# ============================================================
# Utility Functions
# ============================================================

def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_file(path: Path, data: bytes) -> None:
    ensure_dir(path.parent)
    path.write_bytes(data)


def write_hex(path: Path, data: bytes) -> None:
    ensure_dir(path.parent)
    path.write_text(data.hex() + "\n")


def sha384(data: bytes) -> bytes:
    return hashlib.sha384(data).digest()


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def ripemd160(data: bytes) -> bytes:
    return hashlib.new('ripemd160', data).digest()


def encode_varint(value: int) -> bytes:
    """Encode unsigned integer as LEB128 varint."""
    result = bytearray()
    while value >= 0x80:
        result.append((value & 0x7f) | 0x80)
        value >>= 7
    result.append(value & 0x7f)
    return bytes(result)


def fc_pack_uint8(val: int) -> bytes:
    return struct.pack('<B', val)


def fc_pack_uint16(val: int) -> bytes:
    return struct.pack('<H', val)


def fc_pack_uint32(val: int) -> bytes:
    return struct.pack('<I', val)


def fc_pack_uint64(val: int) -> bytes:
    return struct.pack('<Q', val)


def fc_pack_varint(val: int) -> bytes:
    result = bytearray()
    while val >= 0x80:
        result.append((val & 0x7f) | 0x80)
        val >>= 7
    result.append(val & 0x7f)
    return bytes(result)


def fc_pack_varuint64(val: int) -> bytes:
    return fc_pack_varint(val)


def fc_pack_bytes(data: bytes) -> bytes:
    return fc_pack_varint(len(data)) + data


def fc_pack_vector(items: list, pack_item) -> bytes:
    result = fc_pack_varint(len(items))
    for item in items:
        result += pack_item(item)
    return result


def fc_pack_map(items: list, pack_key, pack_value) -> bytes:
    result = fc_pack_varint(len(items))
    for k, v in sorted(items, key=lambda x: pack_key(x[0])):
        result += pack_key(k)
        result += pack_value(v)
    return result


def fc_pack_optional(value: Optional[bytes], pack_inner) -> bytes:
    if value is None:
        return b'\x00'
    return b'\x01' + pack_inner(value)


# ============================================================
# Type-specific packers (matching core's fc::raw::pack)
# ============================================================

def pack_public_key(pk: bytes) -> bytes:
    """Pack PublicKeyVariant: [tag(1)][data(N)]"""
    return bytes([TAG_MLDSA_87]) + pk


def pack_signature_type(sig: bytes, tag: int = 0) -> bytes:
    """Pack SignatureVariant: [tag(1)][key_ref(32)][data(N)]"""
    return bytes([TAG_MLDSA_87]) + b'\x00' * 32 + sig


def pack_mldsa87_public_key(pk: bytes) -> bytes:
    """Pack ML-DSA-87 public key: tag(1) + data(2592)"""
    assert len(pk) == 2592
    return b'\x00' + pk


def pack_mldsa87_signature(sig: bytes) -> bytes:
    """Pack ML-DSA-87 signature: tag(1) + key_ref(32) + sig(4627)"""
    assert len(sig) == 4627
    key_ref = hashlib.sha256(b"test").digest()  # placeholder
    return b'\x00' + key_ref + sig


def pack_mlkem_encapsulation_key(ek: bytes) -> bytes:
    assert len(ek) == ML_KEM_1024_ENCAP_KEY_SIZE
    return b'\x01' + ek


def pack_mlkem_ciphertext(ct: bytes) -> bytes:
    assert len(ct) == ML_KEM_1024_CIPHERTEXT_SIZE
    return b'\x01' + ct


def pack_slhdsa_public_key(pk: bytes, pset: int) -> bytes:
    assert pset in (SLH_DSA_128S_PSET, SLH_DSA_256S_PSET)
    assert len(pk) in (33, 65)  # 1 + 32 or 1 + 64
    return b'\x02' + pk


def pack_slhdsa_signature(sig: bytes, pset: int) -> bytes:
    assert pset in (SLH_DSA_128S_PSET, SLH_DSA_256S_PSET)
    expected = SLH_DSA_128S_SIGNATURE_SIZE if pset == 0x00 else SLH_DSA_256S_SIGNATURE_SIZE
    assert len(sig) == expected
    return b'\x02' + bytes([pset]) + sig


def pack_hybrid_signature(compact_sig: bytes, mldsa_sig: bytes) -> bytes:
    assert len(compact_sig) == HYBRID_COMPACT_SIG_SIZE
    assert len(mldsa_sig) == HYBRID_MLDSA_SIG_SIZE
    return b'\x03' + compact_sig + mldsa_sig


def pack_pq_public_key_type(pk) -> bytes:
    """Pack pq_public_key_type variant."""
    if isinstance(pk, tuple):
        tag, data = pk
    else:
        tag = pk.type
        data = pk.data
    return fc_pack_bytes(bytes([tag]) + data)


def pack_pq_signature_type(sig) -> bytes:
    """Pack pq_signature_type variant."""
    if isinstance(sig, tuple):
        tag, key_ref, data = sig
    else:
        tag = sig.type
        key_ref = sig.key_ref
        data = sig.sig
    return fc_pack_bytes(bytes([tag]) + key_ref + data)


# ============================================================
# Backend Abstraction
# ============================================================

class PQBackend:
    """Abstract PQ crypto backend."""

    def mldsa87_keypair(self) -> tuple[bytes, bytes]:
        raise NotImplementedError

    def mldsa87_sign(self, sk: bytes, msg: bytes) -> bytes:
        raise NotImplementedError

    def mldsa87_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        raise NotImplementedError

    def mlkem_keypair(self) -> tuple[bytes, bytes]:
        raise NotImplementedError

    def mlkem_encaps(self, ek: bytes) -> tuple[bytes, bytes]:
        raise NotImplementedError

    def mlkem_decaps(self, dk: bytes, ct: bytes) -> bytes:
        raise NotImplementedError

    def slhdsa_keypair(self, variant: int) -> tuple[bytes, bytes]:
        raise NotImplementedError

    def slhdsa_sign(self, sk: bytes, msg: bytes) -> bytes:
        raise NotImplementedError

    def slhdsa_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        raise NotImplementedError


class CryptographyBackend(PQBackend):
    """PyCA/cryptography backend."""

    def __init__(self):
        if not HAVE_CRYPTOGRAPHY:
            raise RuntimeError("cryptography not available")
        from cryptography.hazmat.primitives.asymmetric import mldsa as _mldsa, mlkem as _mlkem
        self._mldsa = _mldsa
        self._mlkem = _mlkem

    def mldsa87_keypair(self) -> tuple[bytes, bytes]:
        sk = self._mldsa.MLDSA87PrivateKey.generate()
        pk = sk.public_key()
        return sk.private_bytes_raw(), pk.public_bytes_raw()

    def mldsa87_sign(self, sk: bytes, msg: bytes) -> bytes:
        pk = self._mldsa.MLDSA87PrivateKey.from_seed_bytes(sk)
        return pk.sign(msg)

    def mldsa87_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        try:
            vk = self._mldsa.MLDSA87PublicKey.from_public_bytes(pk)
            vk.verify(sig, msg)
            return True
        except Exception:
            return False

    def mlkem_keypair(self) -> tuple[bytes, bytes]:
        dk = self._mlkem.MLKEM1024PrivateKey.generate()
        ek = dk.public_key()
        return ek.public_bytes_raw(), dk.private_bytes_raw()

    def mlkem_encaps(self, ek: bytes) -> tuple[bytes, bytes]:
        ek_obj = self._mlkem.MLKEM1024PublicKey.from_public_bytes(ek)
        ct, ss = ek_obj.encapsulate()
        return ct, ss

    def mlkem_decaps(self, dk: bytes, ct: bytes) -> bytes:
        dk_obj = self._mlkem.MLKEM1024PrivateKey.from_private_bytes(dk)
        return dk_obj.decapsulate(ct)

    def slhdsa_keypair(self, variant: int) -> tuple[bytes, bytes]:
        raise NotImplementedError("SLH-DSA not available in pyca/cryptography")

    def slhdsa_sign(self, sk: bytes, msg: bytes) -> bytes:
        raise NotImplementedError("SLH-DSA not available in pyca/cryptography")

    def slhdsa_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        raise NotImplementedError("SLH-DSA not available in pyca/cryptography")


class LibOQSBackend(PQBackend):
    """liboqs-python backend."""

    def __init__(self):
        if not HAVE_OQS:
            raise RuntimeError("liboqs-python not available")
        import oqs
        self.oqs = oqs

    def mldsa87_keypair(self) -> tuple[bytes, bytes]:
        kem = self.oqs.Signature("ML-DSA-87")
        pk = bytearray(kem.length_public_key)
        sk = bytearray(kem.length_secret_key)
        kem.keypair(pk, sk)
        return bytes(pk), bytes(sk)

    def mldsa87_sign(self, sk: bytes, msg: bytes) -> bytes:
        kem = self.oqs.Signature("ML-DSA-87")
        sig = bytearray(kem.length_signature)
        kem.sign(sig, msg, sk)
        return bytes(sig)

    def mldsa87_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        kem = self.oqs.Signature("ML-DSA-87")
        return kem.verify(msg, sig, pk) == self.oqs.OQS_SUCCESS

    def mlkem_keypair(self) -> tuple[bytes, bytes]:
        kem = self.oqs.Kem("ML-KEM-1024")
        pk = bytearray(kem.length_public_key)
        sk = bytearray(kem.length_secret_key)
        kem.keypair(pk, sk)
        return bytes(pk), bytes(sk)

    def mlkem_encaps(self, ek: bytes) -> tuple[bytes, bytes]:
        kem = self.oqs.Kem("ML-KEM-1024")
        ct = bytearray(kem.length_ciphertext)
        ss = bytearray(kem.length_shared_secret)
        kem.encaps(ct, ss, ek)
        return bytes(ct), bytes(ss)

    def mlkem_decaps(self, dk: bytes, ct: bytes) -> bytes:
        kem = self.oqs.Kem("ML-KEM-1024")
        ss = bytearray(kem.length_shared_secret)
        kem.decaps(ss, ct, dk)
        return bytes(ss)

    def slhdsa_keypair(self, variant: int) -> tuple[bytes, bytes]:
        # variant 0 = SLH-DSA-128s, 1 = SLH-DSA-256s
        alg = "SLH-DSA-SHA2-128s" if variant == 0 else "SLH-DSA-SHA2-256s"
        sig = self.oqs.Signature(alg)
        pk = bytearray(sig.length_public_key)
        sk = bytearray(sig.length_secret_key)
        sig.keypair(pk, sk)
        # Prepend parameter set identifier to public key
        pset_byte = bytes([SLH_DSA_128S_PSET if variant == 0 else SLH_DSA_256S_PSET])
        return bytes(sk), pset_byte + bytes(pk)

    def slhdsa_sign(self, sk: bytes, msg: bytes) -> bytes:
        # Determine variant from secret key length
        if len(sk) == SLH_DSA_128S_SECRET_KEY_SIZE:
            alg = "SLH-DSA-SHA2-128s"
        elif len(sk) == SLH_DSA_256S_SECRET_KEY_SIZE:
            alg = "SLH-DSA-SHA2-256s"
        else:
            raise ValueError(f"Unknown SLH-DSA secret key length: {len(sk)}")
        sig = self.oqs.Signature(alg)
        sig_bytes = bytearray(sig.length_signature)
        sig.sign(sig_bytes, msg, sk)
        return bytes(sig_bytes)

    def slhdsa_verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        # Determine variant from public key first byte (pset)
        if len(pk) < 1:
            return False
        pset = pk[0]
        if pset == SLH_DSA_128S_PSET:
            alg = "SLH-DSA-SHA2-128s"
        elif pset == SLH_DSA_256S_PSET:
            alg = "SLH-DSA-SHA2-256s"
        else:
            raise ValueError(f"Unknown SLH-DSA parameter set: {pset}")
        vk = self.oqs.Signature(alg)
        return vk.verify(msg, sig, pk[1:]) == self.oqs.OQS_SUCCESS


def get_backend() -> PQBackend:
    """Get best available backend."""
    if HAVE_OQS:
        return LibOQSBackend()
    elif HAVE_CRYPTOGRAPHY:
        return CryptographyBackend()
    else:
        raise RuntimeError("No PQ backend available (need liboqs-python or cryptography>=42)")


# ============================================================
# Corpus Generation
# ============================================================

def generate_mldsa87_corpus(out_dir: Path, backend: PQBackend, count: int = 10):
    """Generate ML-DSA-87 key/signature corpus."""
    pk_dir = out_dir / "mldsa87_public_key"
    sig_dir = out_dir / "mldsa87_signature"
    ensure_dir(pk_dir)
    ensure_dir(sig_dir)

    for i in range(count):
        sk, pk = backend.mldsa87_keypair()  # returns (seed, public_key)
        write_file(pk_dir / f"gen_{i:03d}.bin", pk)

        msg = b"test message " + str(i).encode()
        sig = backend.mldsa87_sign(sk, msg)
        write_file(sig_dir / f"gen_{i:03d}.bin", sig)

    # KAT vector
    sk, pk = backend.mldsa87_keypair()
    write_file(pk_dir / "kat_001.bin", pk)
    msg = b"BTS-PQ-1 KAT test vector"
    sig = backend.mldsa87_sign(sk, msg)
    write_file(sig_dir / "kat_001.bin", sig)


def generate_mlkem1024_corpus(out_dir: Path, backend: PQBackend, count: int = 10):
    ek_dir = out_dir / "mlkem_encapsulation_key"
    ct_dir = out_dir / "mlkem_ciphertext"
    ensure_dir(ek_dir)
    ensure_dir(ct_dir)

    for i in range(count):
        ek, dk = backend.mlkem_keypair()
        write_file(ek_dir / f"gen_{i:03d}.bin", ek)

        ct, ss = backend.mlkem_encaps(ek)
        write_file(ct_dir / f"gen_{i:03d}.bin", ct)


def generate_slhdsa_corpus(out_dir: Path, backend: PQBackend, count: int = 5):
    """Generate both SLH-DSA-128s and SLH-DSA-256s."""
    pk_128_dir = out_dir / "slhdsa_public_key"
    sig_128_dir = out_dir / "slhdsa_signature"
    pk_256_dir = out_dir / "slhdsa_public_key"
    sig_256_dir = out_dir / "slhdsa_signature"

    for d in [pk_128_dir, sig_128_dir, pk_256_dir, sig_256_dir]:
        ensure_dir(d)

    for i in range(count):
        # SLH-DSA-128s
        try:
            sk, pk = backend.slhdsa_keypair(0)  # variant 0 = 128s
            # pk already includes pset byte
            write_file(pk_128_dir / f"128s_{i:03d}.bin", pk)

            msg = b"test message " + str(i).encode()
            sig = backend.slhdsa_sign(sk, msg)
            write_file(sig_128_dir / f"128s_{i:03d}.bin", sig)
        except NotImplementedError:
            # Generate dummy corpus if SLH-DSA not available
            pk_dummy = bytes([SLH_DSA_128S_PSET]) + secrets.token_bytes(SLH_DSA_128S_PUBLIC_KEY_SIZE)
            write_file(pk_128_dir / f"128s_{i:03d}.bin", pk_dummy)
            sig_dummy = secrets.token_bytes(SLH_DSA_128S_SIGNATURE_SIZE)
            write_file(sig_128_dir / f"128s_{i:03d}.bin", sig_dummy)

        # SLH-DSA-256s
        try:
            sk, pk = backend.slhdsa_keypair(1)  # variant 1 = 256s
            pk_256 = pk  # already includes pset
            write_file(pk_256_dir / f"256s_{i:03d}.bin", pk_256)

            sig = backend.slhdsa_sign(sk, msg)
            write_file(sig_256_dir / f"256s_{i:03d}.bin", sig)
        except NotImplementedError:
            # Generate dummy corpus if SLH-DSA not available
            pk_dummy = bytes([SLH_DSA_256S_PSET]) + secrets.token_bytes(SLH_DSA_256S_PUBLIC_KEY_SIZE)
            write_file(pk_256_dir / f"256s_{i:03d}.bin", pk_dummy)
            sig_dummy = secrets.token_bytes(SLH_DSA_256S_SIGNATURE_SIZE)
            write_file(sig_256_dir / f"256s_{i:03d}.bin", sig_dummy)


def generate_hybrid_corpus(out_dir: Path, backend: PQBackend, count: int = 5):
    """Generate hybrid signatures (secp256k1 + ML-DSA-87)."""
    hyb_dir = out_dir / "hybrid_signature"
    ensure_dir(hyb_dir)

    # Use cryptography for secp256k1
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

    for i in range(count):
        # Generate secp256k1 key
        sk_ec = ec.generate_private_key(ec.SECP256K1())
        pk_ec = sk_ec.public_key()

        # ML-DSA-87 (returns seed, public_key)
        sk_mldsa, pk_mldsa = backend.mldsa87_keypair()

        # Sign with both
        msg = b"hybrid test " + str(i).encode()
        sig_ec_der = sk_ec.sign(msg, ec.ECDSA(hashes.SHA256()))
        # Convert DER to compact format (r, s, recovery_id)
        r, s = decode_dss_signature(sig_ec_der)
        # For corpus generation, use a dummy recovery_id (0)
        # In production, the recovery_id would be computed from the signature
        sig_ec_compact = r.to_bytes(32, 'big') + s.to_bytes(32, 'big') + b'\x00'
        assert len(sig_ec_compact) == 65
        sig_mldsa = backend.mldsa87_sign(sk_mldsa, msg)

        # Pack hybrid: compact_secp256k1(65) + ML-DSA-87_sig(4627) = 4692
        hybrid_packed = pack_hybrid_signature(sig_ec_compact, sig_mldsa)
        write_file(hyb_dir / f"gen_{i:03d}.bin", hybrid_packed)


def generate_variant_wrappers(out_dir: Path, backend: PQBackend, count: int = 10):
    """Generate pq_public_key_type and pq_signature_type variant corpus."""
    pk_dir = out_dir / "pq_public_key_type"
    sig_dir = out_dir / "pq_signature_type"
    ensure_dir(pk_dir)
    ensure_dir(sig_dir)

    for i in range(count):
        # ML-DSA-87 public key
        sk, pk = backend.mldsa87_keypair()  # returns (seed, public_key)
        pk_packed = pack_pq_public_key_type((TAG_MLDSA_87, pk))
        write_file(pk_dir / f"mldsa87_{i:03d}.bin", pk_packed)

        sig = backend.mldsa87_sign(sk, b"test")
        sig_packed = pack_pq_signature_type((TAG_MLDSA_87, hashlib.sha256(b"test").digest(), sig))
        write_file(sig_dir / f"mldsa87_sig_{i:03d}.bin", sig_packed)

    # ML-KEM encapsulation key
    for i in range(min(count, 3)):
        ek, dk = backend.mlkem_keypair()
        ek_packed = pack_pq_public_key_type((TAG_MLDSA_65, ek))  # tag 1 for ML-KEM
        write_file(pk_dir / f"mlkem_ek_{i:03d}.bin", ek_packed)


def write_pq_dict(out_dir: Path):
    """Write pq.dict for libFuzzer."""
    dict_path = out_dir / "pq.dict"
    dict_content = """# Tag bytes
"\\x00"  # ML-DSA-87
"\\x01"  # ML-DSA-65
"\\x02"  # SLH-DSA
"\\x03"  # Hybrid
"\\x03"  # SHA-256 Commitment
"\\x04"  # HQC (reserved)
"\\x05"  # FN-DSA (reserved)

# SLH-DSA parameter-set
"\\x00"  # 128s
"\\x01"  # 256s

# Size constants (LE)
"\\x00\\x0a\\x27"  # 2592 (ML-DSA-87 pk)
"\\x12\\x05"      # 4627 (ML-DSA-87 sig)
"\\x00\\x07\\xa0"  # 1952 (ML-DSA-65 pk)
"\\x0c\\x0e"      # 3309 (ML-DSA-65 sig)
"\\x06\\x20"      # 1568 (ML-KEM-1024 EK/CT)
"\\x0c\\x60"      # 3168 (ML-KEM-1024 DK)
"\\x1e\\xd8"      # 7856 (SLH-DSA-128s sig)
"\\x74\\x5e"      # 29792 (SLH-DSA-256s sig)
"\\x24\\x54"      # 4692 (Hybrid sig)

# Parameter set prefixes for SLH-DSA
"\\x02\\x00"  # SLH-DSA-128s tag+pset
"\\x02\\x01"  # SLH-DSA-256s tag+pset

# Hybrid signature prefix
"\\x03"  # Hybrid tag
"""
    dict_path.write_text(dict_content.strip() + "\n")


# ============================================================
# Main
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Generate PQ codec fuzzing corpus")
    parser.add_argument("output_dir", type=Path, help="Output directory for corpus")
    parser.add_argument("--count", type=int, default=20, help="Number of generated samples per type")
    parser.add_argument("--backend", choices=["auto", "openssl", "liboqs"], default="auto",
                        help="Backend to use (auto selects best available)")
    args = parser.parse_args()

    # Select backend
    if args.backend == "liboqs":
        if not HAVE_OQS:
            print("ERROR: liboqs-python not available", file=sys.stderr)
            sys.exit(1)
        backend = LibOQSBackend()
    elif args.backend == "openssl":
        if not HAVE_CRYPTOGRAPHY:
            print("ERROR: cryptography not available", file=sys.stderr)
            sys.exit(1)
        backend = CryptographyBackend()
    else:
        # auto
        backend = get_backend()

    print(f"Using backend: {backend.__class__.__name__}")
    print(f"Generating corpus in: {args.output_dir}")

    # Generate corpus for each type
    generate_mldsa87_corpus(args.output_dir, backend, args.count)
    print("Generated ML-DSA-87 corpus")

    generate_mlkem1024_corpus(args.output_dir, backend, args.count)
    print("Generated ML-KEM-1024 corpus")

    generate_slhdsa_corpus(args.output_dir, backend, args.count)
    print("Generated SLH-DSA corpus")

    generate_hybrid_corpus(args.output_dir, backend, args.count)
    print("Generated Hybrid corpus")

    generate_variant_wrappers(args.output_dir, backend, args.count)
    print("Generated variant wrapper corpus")

    write_pq_dict(args.output_dir)
    print("Generated pq.dict")

    print("Corpus generation complete!")


if __name__ == "__main__":
    main()