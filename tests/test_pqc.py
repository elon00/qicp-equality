"""Unit test suite for real PQClean-backed ML-DSA-65 and ML-KEM-768 (via pqcrypto)."""
import unittest

from core.pqc.ml_dsa import (
    PUBLIC_KEY_SIZE,
    SECRET_KEY_SIZE,
    SIGNATURE_SIZE,
    HybridPqcSigner,
    MLDSA65KeyPair,
)
from core.pqc.ml_kem import (
    CIPHERTEXT_SIZE,
    MLKEM768,
    SHARED_SECRET_SIZE,
)
from core.pqc.ml_kem import PUBLIC_KEY_SIZE as KEM_EK_SIZE
from core.pqc.ml_kem import SECRET_KEY_SIZE as KEM_DK_SIZE


class TestPostQuantumCryptography(unittest.TestCase):
    """Verifies real ML-DSA-65 (FIPS 204) and ML-KEM-768 (FIPS 203) via pqcrypto."""

    def test_ml_dsa_65_signature_lifecycle_and_forgery_rejection(self):
        pair = MLDSA65KeyPair.generate()
        self.assertEqual(len(pair.public_key_bytes), PUBLIC_KEY_SIZE)
        self.assertEqual(len(pair.secret_key_bytes), SECRET_KEY_SIZE)
        msg = b"Grant Proposal #001: Moolnivasi Agricultural Collective"
        sig = pair.sign(msg)
        self.assertEqual(len(sig), SIGNATURE_SIZE)

        # 1. Valid signature verifies
        self.assertTrue(pair.verify(pair.public_key_bytes, msg, sig))

        # 2. Tampered message fails verification
        tampered_msg = b"Grant Proposal #001: Tampered Recipient"
        self.assertFalse(pair.verify(pair.public_key_bytes, tampered_msg, sig))

        # 3. Single-bit signature tampering fails verification
        corrupted = bytearray(sig)
        corrupted[len(corrupted) // 2] ^= 0x01
        self.assertFalse(pair.verify(pair.public_key_bytes, msg, bytes(corrupted)))

        # 4. Wrong public key fails verification
        other_pair = MLDSA65KeyPair.generate()
        self.assertFalse(pair.verify(other_pair.public_key_bytes, msg, sig))

        # 5. Zero/arbitrary forged signature fails verification
        self.assertFalse(pair.verify(pair.public_key_bytes, msg, b"\x00" * SIGNATURE_SIZE))

        # 6. Deterministic seed override is explicitly rejected
        with self.assertRaises(ValueError):
            MLDSA65KeyPair.generate(seed=b"\x42" * 32)

    def test_hybrid_ed25519_pqc_signer(self):
        pair = MLDSA65KeyPair.generate()
        hybrid = HybridPqcSigner(pair)
        msg = b"Treasury Timelock Release: 50,000 QICP to SC/ST Livelihood Union"

        envelope = hybrid.sign_envelope(msg)
        self.assertIn("ed25519_signature_hex", envelope)
        self.assertIn("pqc_signature_hex", envelope)
        self.assertIn("payload_sha256", envelope)

        # Valid envelope
        self.assertTrue(HybridPqcSigner.verify_envelope(msg, envelope))

        # Tampered payload digest fails
        tampered_env = dict(envelope)
        tampered_env["payload_sha256"] = "0" * 64
        self.assertFalse(HybridPqcSigner.verify_envelope(msg, tampered_env))

        # Tampered PQC signature fails even when Ed25519 signature is intact
        tampered_pqc = dict(envelope)
        sig_ba = bytearray.fromhex(envelope["pqc_signature_hex"])
        sig_ba[0] ^= 0xFF
        tampered_pqc["pqc_signature_hex"] = sig_ba.hex()
        self.assertFalse(HybridPqcSigner.verify_envelope(msg, tampered_pqc))

    def test_ml_kem_768_key_encapsulation_and_implicit_rejection(self):
        ek, dk = MLKEM768.keygen()
        self.assertEqual(len(ek), KEM_EK_SIZE)
        self.assertEqual(len(dk), KEM_DK_SIZE)

        ct, ss_sender = MLKEM768.encapsulate(ek)
        self.assertEqual(len(ct), CIPHERTEXT_SIZE)
        self.assertEqual(len(ss_sender), SHARED_SECRET_SIZE)

        ss_receiver = MLKEM768.decapsulate(dk, ct)
        self.assertEqual(ss_sender, ss_receiver)

        # Wrong decapsulation key must NOT recover the sender's shared secret
        _, other_dk = MLKEM768.keygen()
        self.assertNotEqual(MLKEM768.decapsulate(other_dk, ct), ss_sender)

        # Corrupted ciphertext must trigger implicit rejection (different secret)
        bad_ct = bytearray(ct)
        bad_ct[0] ^= 0x01
        self.assertNotEqual(MLKEM768.decapsulate(dk, bytes(bad_ct)), ss_sender)


if __name__ == "__main__":
    unittest.main()
