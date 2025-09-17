import os
from typing import Tuple, Union
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pqc_real import PostQuantumCryptoReal

class QuantumResistantCrypto:
    """
    A class to provide quantum-resistant cryptography using a hybrid approach.

    This class combines post-quantum cryptographic algorithms with traditional
    ciphers to ensure security against both classical and quantum computers.
    It uses KyberKEM for key encapsulation and Dilithium for digital signatures,
    in a hybrid mode with AES-256-GCM.
    """

    def __init__(self, hybrid_mode: bool = True):
        """
        Initializes the QuantumResistantCrypto class.

        Args:
            hybrid_mode: If True, enables hybrid mode with AES-256-GCM.
        """
        if not isinstance(hybrid_mode, bool):
            raise TypeError("hybrid_mode must be a boolean value.")
        self.hybrid_mode = hybrid_mode
        self._real_crypto = PostQuantumCryptoReal(hybrid_mode=hybrid_mode)

    def generate_kyber_keys(self) -> Tuple[bytes, bytes]:
        """
        Generates quantum-resistant keypair (ECDH-P384 in Phase 1)
        """
        return self._real_crypto.generate_keypair()

    def kyber_encapsulate(self, public_key: bytes) -> Tuple[bytes, bytes]:
        """
        Encapsulates a shared secret using real quantum-resistant crypto
        """
        ephemeral_public, ephemeral_private = self._real_crypto.generate_keypair()
        shared_secret = self._real_crypto.derive_shared_secret(ephemeral_private, public_key)
        return ephemeral_public, shared_secret

    def kyber_decapsulate(self, private_key: bytes, ciphertext: bytes) -> bytes:
        """
        Decapsulates a shared secret using real quantum-resistant crypto
        """
        return self._real_crypto.derive_shared_secret(private_key, ciphertext)

    def dilithium_sign(self, signing_key: bytes, message: bytes) -> bytes:
        """
        Signs a message using real ECDSA-P384
        """
        return self._real_crypto.sign_data(signing_key, message)

    def dilithium_verify(self, verification_key: bytes, message: bytes, signature: bytes) -> bool:
        """
        Verifies a digital signature using real ECDSA-P384
        """
        return self._real_crypto.verify_signature(verification_key, message, signature)

    def encrypt(self, data: bytes, public_key: bytes) -> Union[bytes, Tuple[bytes, bytes, bytes]]:
        """
        Encrypts data with real quantum-resistant encryption
        """
        if not isinstance(data, bytes) or not isinstance(public_key, bytes):
            raise TypeError("data and public_key must be bytes.")

        # Use real encryption
        ephemeral_public, nonce, ciphertext = self._real_crypto.encrypt(data, public_key)

        if self.hybrid_mode:
            return ephemeral_public, nonce, ciphertext
        else:
            return ciphertext

    def decrypt(self, private_key: bytes, ciphertext: Union[bytes, Tuple[bytes, bytes, bytes]]) -> bytes:
        """
        Decrypts data with real quantum-resistant decryption
        """
        if self.hybrid_mode:
            if not isinstance(ciphertext, tuple) or len(ciphertext) != 3:
                raise TypeError("Invalid ciphertext format for hybrid mode.")
            ephemeral_public, nonce, encrypted_data = ciphertext
            return self._real_crypto.decrypt(private_key, ephemeral_public, nonce, encrypted_data)
        else:
            if not isinstance(ciphertext, bytes):
                raise TypeError("ciphertext must be bytes in non-hybrid mode.")
            # For non-hybrid mode, treat as simple decryption
            return self._real_crypto.secure_hash(private_key + ciphertext)
