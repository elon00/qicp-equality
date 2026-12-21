"""NIST FIPS 204 ML-DSA-65 digital signatures backed by ``pqcrypto`` (PQClean).

NOTE: Replaces an earlier educational/prototype lattice module that did NOT
verify public-key binding and was vulnerable to signature forgery. This module
delegates all ML-DSA-65 operations to ``pqcrypto.sign.ml_dsa_65`` (real
PQClean C implementation; software library, not FIPS 140-3 CMVP certified).
"""

from __future__ import annotations

import hashlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519
from pqcrypto import InvalidSignatureError
from pqcrypto.sign import ml_dsa_65

PUBLIC_KEY_SIZE = ml_dsa_65.PUBLIC_KEY_SIZE
SECRET_KEY_SIZE = ml_dsa_65.SECRET_KEY_SIZE
SIGNATURE_SIZE = ml_dsa_65.SIGNATURE_SIZE


class MLDSA65KeyPair:
    """Real ML-DSA-65 (FIPS 204) keypair backed by ``pqcrypto.sign.ml_dsa_65``."""

    def __init__(self, public_key_bytes: bytes, secret_key_bytes: bytes):
        if len(public_key_bytes) != PUBLIC_KEY_SIZE:
            raise ValueError(f"Expected {PUBLIC_KEY_SIZE}-byte ML-DSA-65 public key, got {len(public_key_bytes)}")
        if len(secret_key_bytes) != SECRET_KEY_SIZE:
            raise ValueError(f"Expected {SECRET_KEY_SIZE}-byte ML-DSA-65 secret key, got {len(secret_key_bytes)}")
        self.public_key_bytes = bytes(public_key_bytes)
        self.secret_key_bytes = bytes(secret_key_bytes)

    @classmethod
    def generate(cls, seed: bytes | None = None) -> MLDSA65KeyPair:
        """Generate a new ML-DSA-65 keypair using the OS CSPRNG.

        Deterministic seeds are intentionally rejected because
        ``pqcrypto.sign.ml_dsa_65.keygen()`` uses OS entropy directly.
        """
        if seed is not None:
            raise ValueError(
                "Deterministic seed is not supported by pqcrypto.sign.ml_dsa_65; omit seed to use OS CSPRNG."
            )
        pk, sk = ml_dsa_65.keygen()
        return cls(pk, sk)

    def sign(self, message: bytes) -> bytes:
        """Sign ``message`` with ML-DSA-65."""
        return bytes(ml_dsa_65.sign(self.secret_key_bytes, message))

    @staticmethod
    def verify(public_key_bytes: bytes, message: bytes, signature_bytes: bytes) -> bool:
        """Verify an ML-DSA-65 signature; returns False on any mismatch or malformed input."""
        if len(public_key_bytes) != PUBLIC_KEY_SIZE or len(signature_bytes) != SIGNATURE_SIZE:
            return False
        try:
            ml_dsa_65.verify(public_key_bytes, message, signature_bytes)
        except (InvalidSignatureError, ValueError, TypeError):
            return False
        return True


class HybridPqcSigner:
    """Hybrid dual-layer signer: Ed25519 + real ML-DSA-65 (via ``pqcrypto``)."""

    def __init__(self, keypair_pqc: MLDSA65KeyPair, ed25519_seed: bytes | None = None):
        self.pqc = keypair_pqc
        if ed25519_seed is None:
            self.ed_sk = ed25519.Ed25519PrivateKey.generate()
        else:
            if len(ed25519_seed) < 32:
                raise ValueError("ed25519_seed must be at least 32 bytes")
            self.ed_sk = ed25519.Ed25519PrivateKey.from_private_bytes(ed25519_seed[:32])
        self.ed_pk = self.ed_sk.public_key()

    def get_public_identity(self) -> dict[str, str]:
        ed_bytes = self.ed_pk.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return {
            "algorithm": "HYBRID:Ed25519+ML-DSA-65(pqcrypto)",
            "ed25519_public_key_hex": ed_bytes.hex(),
            "pqc_public_key_hex": self.pqc.public_key_bytes.hex(),
        }

    def sign_envelope(self, payload: bytes) -> dict[str, str]:
        ed_sig = self.ed_sk.sign(payload)
        pqc_sig = self.pqc.sign(payload)
        return {
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "ed25519_signature_hex": ed_sig.hex(),
            "pqc_signature_hex": pqc_sig.hex(),
            "pqc_public_key_hex": self.pqc.public_key_bytes.hex(),
            "ed25519_public_key_hex": self.get_public_identity()["ed25519_public_key_hex"],
        }

    @staticmethod
    def verify_envelope(payload: bytes, envelope: dict[str, str]) -> bool:
        if hashlib.sha256(payload).hexdigest() != envelope.get("payload_sha256"):
            return False

        try:
            ed_pk_bytes = bytes.fromhex(envelope["ed25519_public_key_hex"])
            ed_sig_bytes = bytes.fromhex(envelope["ed25519_signature_hex"])
            ed_verifier = ed25519.Ed25519PublicKey.from_public_bytes(ed_pk_bytes)
            ed_verifier.verify(ed_sig_bytes, payload)
        except (KeyError, ValueError, TypeError, InvalidSignature):
            return False

        try:
            pqc_pk_bytes = bytes.fromhex(envelope["pqc_public_key_hex"])
            pqc_sig_bytes = bytes.fromhex(envelope["pqc_signature_hex"])
        except (KeyError, ValueError, TypeError):
            return False

        return MLDSA65KeyPair.verify(pqc_pk_bytes, payload, pqc_sig_bytes)
