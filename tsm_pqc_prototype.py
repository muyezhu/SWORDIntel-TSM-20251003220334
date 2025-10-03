import os
from typing import Tuple

# Note: This prototype requires the 'cryptography' library.
# Install it with: pip install cryptography
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


class KyberKEM:
    """
    A functional stub for the CRYSTALS-Kyber Key Encapsulation Mechanism (KEM).

    This class simulates the behavior of KyberKEM, providing the necessary
    interface for key generation, encapsulation, and decapsulation without
    performing actual cryptographic operations. It is intended for prototyping
    and testing purposes.

    Parameters:
        security_level (int): The desired security level (e.g., 1, 3, 5).
                              Corresponds to NIST security levels.
    """
    def __init__(self, security_level: int = 3):
        if security_level not in [1, 3, 5]:
            raise ValueError("Invalid security level. Must be 1, 3, or 5.")
        self.security_level = security_level
        self._keysize_map = {
            1: (800, 800),    # Public key, Secret key sizes in bytes for Level 1
            3: (1184, 2400),  # Level 3
            5: (1568, 3168)   # Level 5
        }
        self._ciphertext_size = {
            1: 768,
            3: 1088,
            5: 1568
        }[security_level]
        self._shared_secret_size = 32  # Kyber always produces a 32-byte shared secret

    def keygen(self) -> Tuple[bytes, bytes]:
        """
        Generates a public and private key pair.

        Returns:
            Tuple[bytes, bytes]: A tuple containing the public key and the secret key.
        """
        pk_size, sk_size = self._keysize_map[self.security_level]
        public_key = os.urandom(pk_size)
        secret_key = os.urandom(sk_size)
        return public_key, secret_key

    def encaps(self, public_key: bytes) -> Tuple[bytes, bytes]:
        """
        Encapsulates a shared secret using the public key.

        Args:
            public_key (bytes): The public key for encapsulation.

        Returns:
            Tuple[bytes, bytes]: A tuple containing the ciphertext (encapsulated key)
                                 and the shared secret.
        """
        pk_size, _ = self._keysize_map[self.security_level]
        if len(public_key) != pk_size:
            raise ValueError(f"Invalid public key size for security level {self.security_level}.")
        
        ciphertext = os.urandom(self._ciphertext_size)
        shared_secret = os.urandom(self._shared_secret_size)
        return ciphertext, shared_secret

    def decaps(self, ciphertext: bytes, secret_key: bytes) -> bytes:
        """
        Decapsulates a ciphertext to retrieve the shared secret.

        Args:
            ciphertext (bytes): The ciphertext to decapsulate.
            secret_key (bytes): The secret key for decapsulation.

        Returns:
            bytes: The retrieved shared secret.
        """
        _, sk_size = self._keysize_map[self.security_level]
        if len(ciphertext) != self._ciphertext_size:
            raise ValueError("Invalid ciphertext size.")
        if len(secret_key) != sk_size:
            raise ValueError(f"Invalid secret key size for security level {self.security_level}.")

        return os.urandom(self._shared_secret_size)


class DilithiumSign:
    """
    A functional stub for the CRYSTALS-Dilithium digital signature scheme.

    This class simulates the behavior of Dilithium, providing the necessary
    interface for key generation, signing, and verification without performing
    actual cryptographic operations. It is intended for prototyping and
    testing purposes.

    Parameters:
        level (int): The desired security level (e.g., 2, 3, 5).
                     Corresponds to NIST security levels.
    """
    def __init__(self, level: int = 3):
        if level not in [2, 3, 5]:
            raise ValueError("Invalid security level. Must be 2, 3, or 5.")
        self.level = level
        self._keysize_map = {
            2: (1312, 2528),  # Public key, Secret key sizes in bytes for Level 2
            3: (1952, 4000),  # Level 3
            5: (2592, 4864)   # Level 5
        }
        self._signature_size = {
            2: 2420,
            3: 3293,
            5: 4595
        }[level]

    def keygen(self) -> Tuple[bytes, bytes]:
        """
        Generates a public (verification) and private (signing) key pair.

        Returns:
            Tuple[bytes, bytes]: A tuple containing the verification key and the signing key.
        """
        vk_size, sk_size = self._keysize_map[self.level]
        verification_key = os.urandom(vk_size)
        signing_key = os.urandom(sk_size)
        return verification_key, signing_key

    def sign(self, message: bytes, signing_key: bytes) -> bytes:
        """
        Signs a message using the private signing key.

        Args:
            message (bytes): The message to sign.
            signing_key (bytes): The private key for signing.

        Returns:
            bytes: The digital signature.
        """
        _, sk_size = self._keysize_map[self.level]
        if len(signing_key) != sk_size:
            raise ValueError(f"Invalid signing key size for security level {self.level}.")
        
        return os.urandom(self._signature_size)

    def verify(self, message: bytes, signature: bytes, verification_key: bytes) -> bool:
        """
        Verifies a signature against a message and public verification key.

        Args:
            message (bytes): The message that was signed.
            signature (bytes): The signature to verify.
            verification_key (bytes): The public key for verification.

        Returns:
            bool: True if the signature is valid, False otherwise. In this stub,
                  it always returns True if the inputs have the correct size.
        """
        vk_size, _ = self._keysize_map[self.level]
        if len(verification_key) != vk_size:
            raise ValueError(f"Invalid verification key size for security level {self.level}.")
        if len(signature) != self._signature_size:
            raise ValueError("Invalid signature size.")
            
        return True


class QuantumResistantCrypto:
    """
    A prototype implementation of a quantum-resistant cryptographic module.

    This class provides a high-level interface for hybrid post-quantum
    and classical cryptography. It combines CRYSTALS-Kyber for key exchange
    and CRYSTALS-Dilithium for digital signatures with AES-256-GCM for
    symmetric encryption, as specified in the TSM v3.0+ roadmap.

    This implementation uses functional stubs for the PQC algorithms.
    """
    def __init__(self, hybrid_mode: bool = True):
        """
        Initializes the cryptographic module.

        Args:
            hybrid_mode (bool): If True, uses a hybrid PQC/classical approach.
                                Defaults to True.
        """
        self.kyber = KyberKEM(security_level=3)
        self.dilithium = DilithiumSign(level=3)
        self.hybrid_mode = hybrid_mode
        self._aes_key_size = 32  # AES-256
        self._aes_nonce_size = 12 # 96 bits is recommended for GCM

    def generate_kem_keys(self) -> Tuple[bytes, bytes]:
        """Generates a key pair for Key Encapsulation."""
        return self.kyber.keygen()

    def generate_signature_keys(self) -> Tuple[bytes, bytes]:
        """Generates a key pair for Digital Signatures."""
        return self.dilithium.keygen()

    def hybrid_encrypt(self, plaintext: bytes, recipient_pk: bytes) -> bytes:
        """
        Encrypts data using a hybrid AES-256-GCM + Kyber scheme.

        The process involves:
        1. Generating a shared secret and its encapsulation (ciphertext) via Kyber.
        2. Using the shared secret to encrypt the plaintext with AES-256-GCM.
        3. Prepending the Kyber ciphertext to the AES ciphertext.

        Args:
            plaintext (bytes): The data to encrypt.
            recipient_pk (bytes): The recipient's Kyber public key.

        Returns:
            bytes: The combined ciphertext (Kyber ciphertext + AES nonce + AES tag + AES ciphertext).
        
        Raises:
            ValueError: If the recipient public key is invalid.
        """
        if not self.hybrid_mode:
            raise RuntimeError("Hybrid mode is not enabled.")

        # 1. Encapsulate a new symmetric key using Kyber
        kyber_ciphertext, shared_secret = self.kyber.encaps(recipient_pk)

        # 2. Use the shared secret for AES-GCM encryption
        aesgcm = AESGCM(shared_secret)
        nonce = os.urandom(self._aes_nonce_size)
        aes_ciphertext = aesgcm.encrypt(nonce, plaintext, None) # No associated data

        # 3. Combine Kyber ciphertext and AES ciphertext
        return kyber_ciphertext + nonce + aes_ciphertext

    def hybrid_decrypt(self, combined_ciphertext: bytes, recipient_sk: bytes) -> bytes:
        """
        Decrypts data from the hybrid AES-256-GCM + Kyber scheme.

        The process involves:
        1. Splitting the Kyber ciphertext from the AES ciphertext.
        2. Decapsulating the Kyber ciphertext to retrieve the shared secret.
        3. Using the shared secret to decrypt the AES-256-GCM ciphertext.

        Args:
            combined_ciphertext (bytes): The combined ciphertext from hybrid_encrypt.
            recipient_sk (bytes): The recipient's Kyber secret key.

        Returns:
            bytes: The original decrypted plaintext.

        Raises:
            ValueError: If the ciphertext or secret key is malformed.
            cryptography.exceptions.InvalidTag: If the ciphertext authentication fails.
        """
        if not self.hybrid_mode:
            raise RuntimeError("Hybrid mode is not enabled.")

        # 1. Split the components
        kyber_ct_size = self.kyber._ciphertext_size
        kyber_ciphertext = combined_ciphertext[:kyber_ct_size]
        nonce = combined_ciphertext[kyber_ct_size : kyber_ct_size + self._aes_nonce_size]
        aes_ciphertext = combined_ciphertext[kyber_ct_size + self._aes_nonce_size:]

        if len(kyber_ciphertext) != kyber_ct_size or len(nonce) != self._aes_nonce_size:
            raise ValueError("Malformed combined ciphertext.")

        # 2. Decapsulate to get the shared secret
        shared_secret = self.kyber.decaps(kyber_ciphertext, recipient_sk)

        # 3. Decrypt using AES-GCM
        aesgcm = AESGCM(shared_secret)
        try:
            plaintext = aesgcm.decrypt(nonce, aes_ciphertext, None)
        except InvalidTag:
            # This is a critical security failure!
            raise InvalidTag("Ciphertext authentication failed. Do not trust the plaintext.")
            
        return plaintext

    def sign(self, message: bytes, signing_key: bytes) -> bytes:
        """
        Signs a message using the Dilithium private key.

        Args:
            message (bytes): The message to sign.
            signing_key (bytes): The private (signing) key.

        Returns:
            bytes: The digital signature.
        """
        return self.dilithium.sign(message, signing_key)

    def verify(self, message: bytes, signature: bytes, verification_key: bytes) -> bool:
        """
        Verifies a signature using the Dilithium public key.

        Args:
            message (bytes): The message that was signed.
            signature (bytes): The signature to verify.
            verification_key (bytes): The public (verification) key.

        Returns:
            bool: True if the signature is valid, False otherwise.
        """
        return self.dilithium.verify(message, signature, verification_key)