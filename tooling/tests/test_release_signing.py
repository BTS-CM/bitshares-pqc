"""End-to-end tests for the release signing pipeline.

The tests use a real SoftHSM token, real pyhsslms keys, and real
ML-DSA-87 signatures from OpenSSL 3.5. Nothing is mocked.
"""

from __future__ import annotations

import contextlib
import fcntl
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from softhsm_support import shared_token  # noqa: E402

from release_signing.cli import main as cli_main  # noqa: E402
from release_signing.dual import (  # noqa: E402
    LMS_PLACEHOLDER,
    MLDSA_PLACEHOLDER,
    PlaceholderRefused,
    SigningError,
    sign_artifact,
    verify_artifact,
)
from release_signing.lms import (  # noqa: E402
    LmsBusyError,
    LmsExhaustedError,
    LmsSigner,
    LmsStateError,
)
from release_signing.mldsa import detect_backend  # noqa: E402
from release_signing.vault import (  # noqa: E402
    PlaintextVault,
    SoftHsmVault,
    VaultError,
    VaultIntegrityError,
)

HAS_PKCS11 = importlib.util.find_spec("pkcs11") is not None
HAS_LMS = importlib.util.find_spec("pyhsslms") is not None
MLDSA = detect_backend()
TOKEN = shared_token() if HAS_PKCS11 else None

VAULT_READY = bool(TOKEN)
MLDSA_READY = MLDSA is not None
LMS_READY = HAS_LMS and VAULT_READY


def require_vault() -> bool:
    return VAULT_READY


def make_vault() -> SoftHsmVault:
    return SoftHsmVault(
        module_path=TOKEN["module"],
        token_label=TOKEN["token"],
        pin=TOKEN["pin"],
        key_label=f"vault-{uuid.uuid4().hex[:12]}",
    )


class TestVault(unittest.TestCase):

    @unittest.skipUnless(VAULT_READY, "SoftHSM2 or python-pkcs11 not available")
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.vault = make_vault()

    def tearDown(self):
        if hasattr(self, "vault"):
            self.vault.close()
        if hasattr(self, "directory"):
            self.directory.cleanup()

    def test_roundtrip(self):
        blob = self.vault.seal("object-a", b"private key material")
        self.assertEqual(self.vault.unseal("object-a", blob), b"private key material")

    def test_tampered_blob_rejected(self):
        blob = bytearray(self.vault.seal("object-a", b"private key material"))
        blob[-1] ^= 0x01
        with self.assertRaises(VaultIntegrityError):
            self.vault.unseal("object-a", bytes(blob))

    def test_wrong_object_name_rejected(self):
        blob = self.vault.seal("object-a", b"private key material")
        with self.assertRaises(VaultIntegrityError):
            self.vault.unseal("object-b", blob)

    def test_key_is_not_extractable(self):
        import pkcs11
        key = self.vault._ensure_key()
        self.assertFalse(bool(key[pkcs11.Attribute.EXTRACTABLE]))
        self.assertTrue(bool(key[pkcs11.Attribute.SENSITIVE]))

    def test_key_survives_session_restart(self):
        label = self.vault.key_label
        blob = self.vault.seal("object-a", b"persisted")
        self.vault.close()
        replacement = SoftHsmVault(
            module_path=TOKEN["module"], token_label=TOKEN["token"],
            pin=TOKEN["pin"], key_label=label,
        )
        try:
            self.assertEqual(replacement.unseal("object-a", blob), b"persisted")
        finally:
            replacement.close()

    def test_plaintext_vault_requires_flag(self):
        with self.assertRaises(VaultError):
            PlaintextVault()
        vault = PlaintextVault(allow_plaintext=True)
        self.assertEqual(vault.unseal("x", vault.seal("x", b"abc")), b"abc")


class TestMlDsa(unittest.TestCase):

    @unittest.skipUnless(MLDSA_READY, "OpenSSL 3.5 ML-DSA-87 not available")
    def test_sign_and_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            private_path = base / "key.pem"
            public_path = base / "key.pub"
            artifact = base / "artifact.bin"
            artifact.write_bytes(b"release artifact\n")
            MLDSA.generate(private_path, public_path)
            signature = MLDSA.sign_file(private_path, artifact)
            self.assertEqual(len(signature), 4627)
            self.assertTrue(MLDSA.verify_file(public_path, artifact, signature))

    @unittest.skipUnless(MLDSA_READY, "OpenSSL 3.5 ML-DSA-87 not available")
    def test_one_bit_change_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            private_path = base / "key.pem"
            public_path = base / "key.pub"
            artifact = base / "artifact.bin"
            artifact.write_bytes(b"release artifact\n")
            MLDSA.generate(private_path, public_path)
            signature = MLDSA.sign_file(private_path, artifact)
            artifact.write_bytes(b"release artifacT\n")
            self.assertFalse(MLDSA.verify_file(public_path, artifact, signature))

    @unittest.skipUnless(MLDSA_READY, "OpenSSL 3.5 ML-DSA-87 not available")
    def test_private_key_is_private(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            private_path = base / "key.pem"
            public_path = base / "key.pub"
            MLDSA.generate(private_path, public_path)
            self.assertEqual(private_path.stat().st_mode & 0o777, 0o600)


class TestLms(unittest.TestCase):

    @unittest.skipUnless(LMS_READY, "pyhsslms or SoftHSM2 not available")
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.base = Path(self.directory.name) / "release-lms"
        self.vault = make_vault()
        self.signer = LmsSigner.generate(self.base, self.vault, params="h5")

    def tearDown(self):
        self.vault.close()
        self.directory.cleanup()

    def test_initial_state(self):
        report = self.signer.describe()
        self.assertEqual(report["max_signatures"], 32)
        self.assertEqual(report["used"], 0)
        self.assertEqual(report["remaining"], 32)

    def test_sign_and_verify(self):
        signature = self.signer.sign(b"artifact one")
        self.assertTrue(self.signer.verify(b"artifact one", signature.signature))
        self.assertFalse(self.signer.verify(b"artifact two", signature.signature))
        self.assertEqual(signature.index, 1)
        self.assertEqual(signature.remaining, 31)

    def test_state_persists_across_load(self):
        self.signer.sign(b"one")
        self.signer.sign(b"two")
        reloaded = LmsSigner.load(self.base, self.vault)
        self.assertEqual(reloaded.used(), 2)
        signature = reloaded.sign(b"three")
        self.assertEqual(signature.index, 3)

    def test_key_exhaustion(self):
        for index in range(32):
            signature = self.signer.sign(f"message-{index}".encode())
            self.assertEqual(signature.index, index + 1)
        with self.assertRaises(LmsExhaustedError):
            self.signer.sign(b"one too many")

    def test_one_index_rollback_burns_and_continues(self):
        self.signer.sign(b"first")
        historical = self.signer.private_blob_path.read_bytes()
        self.signer.sign(b"second")
        # Restore only the key blob. The ledger still records two used
        # indices, so the signer must burn index two and continue at three.
        self.signer.private_blob_path.write_bytes(historical)
        signature = self.signer.sign(b"third")
        self.assertEqual(signature.index, 3)
        self.assertTrue(self.signer.verify(b"third", signature.signature))

    def test_large_rollback_is_refused(self):
        historical = self.signer.private_blob_path.read_bytes()
        for index in range(6):
            self.signer.sign(f"message-{index}".encode())
        self.signer.private_blob_path.write_bytes(historical)
        with self.assertRaises(LmsStateError):
            self.signer.sign(b"after rollback")

    def test_concurrent_signer_is_rejected(self):
        self.signer.lock_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.signer.lock_path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(LmsBusyError):
                self.signer.sign(b"blocked")
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def test_import_legacy_plaintext_key(self):
        import pyhsslms
        legacy_base = Path(self.directory.name) / "legacy"
        pyhsslms.HssLmsPrivateKey.genkey(
            str(legacy_base), levels=1,
            lms_type=pyhsslms.lms_sha256_m32_h5,
            lmots_type=pyhsslms.lmots_sha256_n32_w8,
        )
        signer = LmsSigner.import_legacy(legacy_base, self.vault)
        self.assertTrue(Path(str(legacy_base) + ".prv.enc").exists())
        signature = signer.sign(b"legacy")
        self.assertTrue(signer.verify(b"legacy", signature.signature))

    def test_tampered_private_blob_is_rejected(self):
        blob = bytearray(self.signer.private_blob_path.read_bytes())
        blob[-1] ^= 0x01
        self.signer.private_blob_path.write_bytes(bytes(blob))
        with self.assertRaises(VaultIntegrityError):
            self.signer.sign(b"tampered")

    def test_tampered_ledger_is_rejected(self):
        blob = bytearray(self.signer.ledger_blob_path.read_bytes())
        blob[-1] ^= 0x01
        self.signer.ledger_blob_path.write_bytes(bytes(blob))
        with self.assertRaises(VaultIntegrityError):
            self.signer.sign(b"tampered")


class DualFixture(unittest.TestCase):

    @unittest.skipUnless(LMS_READY and MLDSA_READY,
                         "LMS or ML-DSA backend not available")
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.base = Path(self.directory.name)
        self.vault = make_vault()
        self.lms = LmsSigner.generate(self.base / "lms", self.vault, params="h5")
        self.mldsa_private = self.base / "mldsa.pem"
        self.mldsa_public = self.base / "mldsa.pub"
        MLDSA.generate(self.mldsa_private, self.mldsa_public)
        self.artifact = self.base / "artifact.bin"
        self.artifact.write_bytes(b"release artifact payload\n")
        self.out = self.base / "signatures"

    def tearDown(self):
        self.vault.close()
        self.directory.cleanup()

    def sign(self, **overrides):
        options = {
            "lms_signer": self.lms,
            "mldsa_backend": MLDSA,
            "mldsa_private_path": self.mldsa_private,
            "mldsa_public_path": self.mldsa_public,
        }
        options.update(overrides)
        return sign_artifact(self.artifact, self.out, **options)


class TestDual(DualFixture):

    def test_sign_and_verify(self):
        record = self.sign()
        self.assertTrue(record["dual_signed"])
        self.assertTrue(record["real_signatures"])
        report = verify_artifact(
            self.artifact, self.out / "artifact.bin.dual.json",
            lms_public_path=self.base / "lms.pub",
            mldsa_public_path=self.mldsa_public,
        )
        self.assertTrue(report["dual_valid"], report)
        self.assertEqual(report["lms_reason"], "ok")
        self.assertEqual(report["mldsa87_reason"], "ok")

    def test_tampered_artifact_is_rejected(self):
        self.sign()
        self.artifact.write_bytes(b"release artifact payloaD\n")
        report = verify_artifact(
            self.artifact, self.out / "artifact.bin.dual.json",
            lms_public_path=self.base / "lms.pub",
            mldsa_public_path=self.mldsa_public,
        )
        self.assertFalse(report["dual_valid"])
        self.assertFalse(report["sha256_ok"])
        self.assertFalse(report["lms_verified"])
        self.assertFalse(report["mldsa87_verified"])

    def test_placeholders_require_explicit_flag(self):
        with self.assertRaises(SigningError):
            self.sign(lms_signer=None)
        record = self.sign(
            lms_signer=None, mldsa_backend=None,
            mldsa_private_path=None, allow_placeholder=True,
        )
        self.assertFalse(record["dual_signed"])
        self.assertFalse(record["real_signatures"])
        self.assertEqual(record["placeholder_legs"], ["lms", "mldsa87"])
        self.assertEqual(bytes.fromhex(record["lms_signature"]), LMS_PLACEHOLDER)
        self.assertEqual(bytes.fromhex(record["mldsa87_signature"]), MLDSA_PLACEHOLDER)

    def test_require_real_refuses_placeholder(self):
        with self.assertRaises(PlaceholderRefused):
            self.sign(lms_signer=None, allow_placeholder=True, require_real=True)

    def test_version_one_record_still_verifies(self):
        record = self.sign()
        legacy = {
            "version": 1,
            "artifact": record["artifact"],
            "artifact_size": record["artifact_size"],
            "sha256": record["sha256"],
            "sha384": record["sha384"],
            "lms_signature": record["lms_signature"],
            "mldsa87_signature": record["mldsa87_signature"],
        }
        path = self.out / "artifact.bin.v1.dual.json"
        path.write_text(json.dumps(legacy), encoding="utf-8")
        report = verify_artifact(
            self.artifact, path,
            lms_public_path=self.base / "lms.pub",
            mldsa_public_path=self.mldsa_public,
        )
        self.assertTrue(report["dual_valid"], report)

    def test_missing_public_keys_fail_closed(self):
        self.sign()
        report = verify_artifact(
            self.artifact, self.out / "artifact.bin.dual.json"
        )
        self.assertFalse(report["dual_valid"])

    def test_fingerprint_mismatch_fails(self):
        self.sign()
        other_private = self.base / "other.pem"
        other_public = self.base / "other.pub"
        MLDSA.generate(other_private, other_public)
        report = verify_artifact(
            self.artifact, self.out / "artifact.bin.dual.json",
            lms_public_path=self.base / "lms.pub",
            mldsa_public_path=other_public,
        )
        self.assertFalse(report["fingerprint_ok"])
        self.assertFalse(report["dual_valid"])


class TestCli(unittest.TestCase):

    @unittest.skipUnless(LMS_READY and MLDSA_READY,
                         "LMS or ML-DSA backend not available")
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.base = Path(self.directory.name)
        self.lms = self.base / "release-lms"
        self.mldsa = self.base / "release-mldsa"
        self.out = self.base / "signatures"
        self.artifact = self.base / "artifact.bin"
        self.artifact.write_bytes(b"release artifact payload\n")
        self.hsm = [
            "--vault", "softhsm",
            "--hsm-module", TOKEN["module"],
            "--hsm-token", TOKEN["token"],
        ]
        os.environ["BTS_HSM_PIN"] = TOKEN["pin"]

    def tearDown(self):
        self.directory.cleanup()

    def _run(self, arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = cli_main(arguments)
        return code, output.getvalue()

    def test_keygen_sign_verify(self):
        code, _ = self._run([
            "keygen", "--lms-key", str(self.lms), "--mldsa-key", str(self.mldsa),
            "--lms-params", "h5", "--out-dir", str(self.out), *self.hsm,
        ])
        self.assertEqual(code, 0)
        code, _ = self._run([
            "sign", "--artifact", str(self.artifact),
            "--lms-key", str(self.lms), "--mldsa-key", str(self.mldsa),
            "--out-dir", str(self.out), "--require-real", *self.hsm,
        ])
        self.assertEqual(code, 0)
        code, _ = self._run([
            "verify", "--artifact", str(self.artifact),
            "--dual", str(self.out / "artifact.bin.dual.json"),
            "--lms-pub", str(self.base / "release-lms.pub"),
            "--mldsa-pub", str(self.base / "release-mldsa.pub"),
        ])
        self.assertEqual(code, 0)

        self.artifact.write_bytes(b"release artifact payloaD\n")
        code, _ = self._run([
            "verify", "--artifact", str(self.artifact),
            "--dual", str(self.out / "artifact.bin.dual.json"),
            "--lms-pub", str(self.base / "release-lms.pub"),
            "--mldsa-pub", str(self.base / "release-mldsa.pub"),
        ])
        self.assertEqual(code, 1)

    def test_verify_with_separate_artifact_dir(self):
        code, _ = self._run([
            "keygen", "--lms-key", str(self.lms), "--mldsa-key", str(self.mldsa),
            "--lms-params", "h5", "--out-dir", str(self.out), *self.hsm,
        ])
        self.assertEqual(code, 0)
        code, _ = self._run([
            "sign", "--artifact", str(self.artifact),
            "--lms-key", str(self.lms), "--mldsa-key", str(self.mldsa),
            "--out-dir", str(self.out), "--require-real", *self.hsm,
        ])
        self.assertEqual(code, 0)
        code, _ = self._run([
            "verify", "--artifacts-dir", str(self.out),
            "--artifact-dir", str(self.base),
            "--lms-pub", str(self.base / "release-lms.pub"),
            "--mldsa-pub", str(self.base / "release-mldsa.pub"),
        ])
        self.assertEqual(code, 0)

    def test_missing_keys_exit_two(self):
        code, _ = self._run([
            "sign", "--artifact", str(self.artifact),
            "--lms-key", str(self.base / "absent-lms"),
            "--mldsa-key", str(self.base / "absent-mldsa"),
            "--out-dir", str(self.out),
            "--vault", "none", "--allow-plaintext-keys",
        ])
        self.assertEqual(code, 2)

    def test_placeholder_allowed_exit_zero(self):
        code, _ = self._run([
            "sign", "--artifact", str(self.artifact),
            "--lms-key", str(self.base / "absent-lms"),
            "--mldsa-key", str(self.base / "absent-mldsa"),
            "--out-dir", str(self.out), "--allow-placeholder",
            "--vault", "none", "--allow-plaintext-keys",
        ])
        self.assertEqual(code, 0)
        record = json.loads(
            (self.out / "artifact.bin.dual.json").read_text(encoding="utf-8")
        )
        self.assertFalse(record["real_signatures"])

    def test_require_real_exit_three(self):
        code, _ = self._run([
            "sign", "--artifact", str(self.artifact),
            "--lms-key", str(self.base / "absent-lms"),
            "--mldsa-key", str(self.base / "absent-mldsa"),
            "--out-dir", str(self.out), "--allow-placeholder", "--require-real",
            "--vault", "none", "--allow-plaintext-keys",
        ])
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()
