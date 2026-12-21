"""NIST FIPS 203 ML-KEM-768 key encapsulation backed by ``pqcrypto`` (PQClean).

NOTE: Replaces an earlier educational/prototype module that XOR-masked the
message with ``SHAKE256(c1)`` (recoverable without the decapsulation key). This
module delegates all ML-KEM-768 operations to ``pqcrypto.kem.ml_kem_768``
(real PQClean C implementation; software library, not FIPS 140-3 CMVP certified).
"""

from __future__ import annotations

from pqcrypto.kem import ml_kem_768

PUBLIC_KEY_SIZE = ml_kem_768.PUBLIC_KEY_SIZE
SECRET_KEY_SIZE = ml_kem_768.SECRET_KEY_SIZE
CIPHERTEXT_SIZE = ml_kem_768.CIPHERTEXT_SIZE
SHARED_SECRET_SIZE = ml_kem_768.SHARED_SECRET_SIZE


class MLKEM768:
    """Real ML-KEM-768 (FIPS 203) KEM backed by ``pqcrypto.kem.ml_kem_768``."""

    @staticmethod
    def keygen() -> tuple[bytes, bytes]:
        """Generate (encapsulation_key, decapsulation_key) via OS CSPRNG."""
        ek, dk = ml_kem_768.keygen()
        return bytes(ek), bytes(dk)

    @staticmethod
    def encapsulate(ek: bytes) -> tuple[bytes, bytes]:
        """Encapsulate a 256-bit shared secret under ``ek``."""
        if len(ek) != PUBLIC_KEY_SIZE:
            raise ValueError(f"Expected {PUBLIC_KEY_SIZE}-byte ML-KEM-768 encapsulation key, got {len(ek)}")
        ct, ss = ml_kem_768.encaps(ek)
        return bytes(ct), bytes(ss)

    @staticmethod
    def decapsulate(dk: bytes, ciphertext: bytes) -> bytes:
        """Decapsulate ``ciphertext`` under ``dk`` with implicit rejection."""
        if len(dk) != SECRET_KEY_SIZE:
            raise ValueError(f"Expected {SECRET_KEY_SIZE}-byte ML-KEM-768 decapsulation key, got {len(dk)}")
        if len(ciphertext) != CIPHERTEXT_SIZE:
            raise ValueError(f"Expected {CIPHERTEXT_SIZE}-byte ML-KEM-768 ciphertext, got {len(ciphertext)}")
        return bytes(ml_kem_768.decaps(dk, ciphertext))
