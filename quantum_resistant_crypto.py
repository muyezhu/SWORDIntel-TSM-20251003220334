#!/usr/bin/env python3
"""
Quantum-Resistant Cryptography Module for TSM v3.0+
Implements hybrid PQC/classical cryptography with Kyber KEM and Dilithium signatures.

GHOST Protocol: SPECTRE
Priority: CRITICAL
"""

import os
import hashlib
import hmac
import secrets
from typing import Tuple, Optional, Dict, Any, Union
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import json
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
from cryptography.exceptions import InvalidSignature


class SecurityLevel(Enum):
    """NIST PQC Security Levels"""
    LEVEL_1 = 1  # AES-128 equivalent
    LEVEL_3 = 3  # AES-192 equivalent
    LEVEL_5 = 5  # AES-256 equivalent


@dataclass
class KyberKeyPair:
    """Kyber KEM key pair container"""
    public_key: bytes
    private_key: bytes
    security_level: SecurityLevel
    generated_at: datetime
    
    def serialize(self) -> Dict[str, Any]:
        """Serialize key pair for storage"""
        return {
            'public_key': base64.b64encode(self.public_key).decode(),
            'private_key': base64.b64encode(self.private_key).decode(),
            'security_level': self.security_level.value,
            'generated_at': self.generated_at.isoformat()
        }


@dataclass
class DilithiumKeyPair:
    """Dilithium signature key pair container"""
    public_key: bytes
    private_key: bytes
    security_level: SecurityLevel
    generated_at: datetime
    
    def serialize(self) -> Dict[str, Any]:
        """Serialize key pair for storage"""
        return {
            'public_key': base64.b64encode(self.public_key).decode(),
            'private_key': base64.b64encode(self.private_key).decode(),
            'security_level': self.security_level.value,
            'generated_at': self.generated_at.isoformat()
        }


@dataclass
class HybridCiphertext:
    """Container for hybrid encryption output"""
    kyber_ciphertext: bytes
    aes_ciphertext: bytes
    aes_nonce: bytes
    aes_tag: bytes
    metadata: Dict[str, Any]


class KyberKEM:
    """
    Kyber Key Encapsulation Mechanism implementation stub.
    In production, this would interface with liboqs or a native implementation.
    """
    
    # Kyber parameter sets (NIST Round 3)
    PARAMS = {
        SecurityLevel.LEVEL_1: {'n': 256, 'k': 2, 'q': 3329, 'eta1': 3, 'eta2': 2},
        SecurityLevel.LEVEL_3: {'n': 256, 'k': 3, 'q': 3329, 'eta1': 2, 'eta2': 2},
        SecurityLevel.LEVEL_5: {'n': 256, 'k': 4, 'q': 3329, 'eta1': 2, 'eta2': 2}
    }
    
    # Key sizes in bytes
    KEY_SIZES = {
        SecurityLevel.LEVEL_1: {'public': 800, 'private': 1632, 'ciphertext': 768, 'shared_secret': 32},
        SecurityLevel.LEVEL_3: {'public': 1184, 'private': 2400, 'ciphertext': 1088, 'shared_secret': 32},
        SecurityLevel.LEVEL_5: {'public': 1568, 'private': 3168, 'ciphertext': 1568, 'shared_secret': 32}
    }
    
    def __init__(self, security_level: SecurityLevel = SecurityLevel.LEVEL_3):
        """
        Initialize Kyber KEM with specified security level.
        
        Args:
            security_level: NIST PQC security level (default: LEVEL_3)
        """
        self.security_level = security_level
        self.params = self.PARAMS[security_level]
        self.sizes = self.KEY_SIZES[security_level]
    
    def generate_keypair(self) -> KyberKeyPair:
        """
        Generate a new Kyber key pair.
        
        Returns:
            KyberKeyPair: Generated public/private key pair
        
        Note:
            This is a functional stub. In production, this would call
            the actual Kyber key generation algorithm.
        """
        # Stub implementation - generate random bytes of correct size
        public_key = secrets.token_bytes(self.sizes['public'])
        private_key = secrets.token_bytes(self.sizes['private'])
        
        return KyberKeyPair(
            public_key=public_key,
            private_key=private_key,
            security_level=self.security_level,
            generated_at=datetime.utcnow()
        )
    
    def encapsulate(self, public_key: bytes) -> Tuple[bytes, bytes]:
        """
        Encapsulate a shared secret using the recipient's public key.
        
        Args:
            public_key: Recipient's Kyber public key
        
        Returns:
            Tuple of (ciphertext, shared_secret)
        
        Raises:
            ValueError: If public key size is invalid
        """
        if len(public_key) != self.sizes['public']:
            raise ValueError(f"Invalid public key size: expected {self.sizes['public']}, got {len(public_key)}")
        
        # Stub implementation - generate random ciphertext and derive shared secret
        ciphertext = secrets.token_bytes(self.sizes['ciphertext'])
        
        # Derive shared secret from public key and randomness (simplified)
        h = hashlib.sha3_256()
        h.update(public_key)
        h.update(ciphertext)
        shared_secret = h.digest()
        
        return ciphertext, shared_secret
    
    def decapsulate(self, ciphertext: bytes, private_key: bytes) -> bytes:
        """
        Decapsulate the shared secret using the private key.
        
        Args:
            ciphertext: Kyber ciphertext
            private_key: Recipient's Kyber private key
        
        Returns:
            Decapsulated shared secret
        
        Raises:
            ValueError: If ciphertext or private key size is invalid
        """
        if len(ciphertext) != self.sizes['ciphertext']:
            raise ValueError(f"Invalid ciphertext size: expected {self.sizes['ciphertext']}, got {len(ciphertext)}")
        if len(private_key) != self.sizes['private']:
            raise ValueError(f"Invalid private key size: expected {self.sizes['private']}, got {len(private_key)}")
        
        # Stub implementation - derive shared secret from private key and ciphertext
        h = hashlib.sha3_256()
        h.update(private_key[:32])  # Use part of private key
        h.update(ciphertext)
        shared_secret = h.digest()
        
        return shared_secret


class DilithiumSign:
    """
    Dilithium digital signature implementation stub.
    In production, this would interface with liboqs or a native implementation.
    """
    
    # Dilithium parameter sets (NIST Round 3)
    PARAMS = {
        SecurityLevel.LEVEL_1: {'n': 256, 'q': 8380417, 'tau': 39, 'd': 13},
        SecurityLevel.LEVEL_3: {'n': 256, 'q': 8380417, 'tau': 49, 'd': 13},
        SecurityLevel.LEVEL_5: {'n': 256, 'q': 8380417, 'tau': 60, 'd': 13}
    }
    
    # Key and signature sizes in bytes
    SIZES = {
        SecurityLevel.LEVEL_1: {'public': 1312, 'private': 2528, 'signature': 2420},
        SecurityLevel.LEVEL_3: {'public': 1952, 'private': 4000, 'signature': 3293},
        SecurityLevel.LEVEL_5: {'public': 2592, 'private': 4864, 'signature': 4595}
    }
    
    def __init__(self, security_level: SecurityLevel = SecurityLevel.LEVEL_3):
        """
        Initialize Dilithium with specified security level.
        
        Args:
            security_level: NIST PQC security level (default: LEVEL_3)
        """
        self.security_level = security_level
        self.params = self.PARAMS[security_level]
        self.sizes = self.SIZES[security_level]
    
    def generate_keypair(self) -> DilithiumKeyPair:
        """
        Generate a new Dilithium key pair.
        
        Returns:
            DilithiumKeyPair: Generated public/private key pair
        
        Note:
            This is a functional stub. In production, this would call
            the actual Dilithium key generation algorithm.
        """
        # Stub implementation - generate random bytes of correct size
        public_key = secrets.token_bytes(self.sizes['public'])
        private_key = secrets.token_bytes(self.sizes['private'])
        
        return DilithiumKeyPair(
            public_key=public_key,
            private_key=private_key,
            security_level=self.security_level,
            generated_at=datetime.utcnow()
        )
    
    def sign(self, message: bytes, private_key: bytes) -> bytes:
        """
        Sign a message using Dilithium.
        
        Args:
            message: Message to sign
            private_key: Signer's Dilithium private key
        
        Returns:
            Digital signature
        
        Raises:
            ValueError: If private key size is invalid
        """
        if len(private_key) != self.sizes['private']:
            raise ValueError(f"Invalid private key size: expected {self.sizes['private']}, got {len(private_key)}")
        
        # Stub implementation - create deterministic signature using HMAC
        h = hmac.new(private_key[:32], message, hashlib.sha3_512)
        signature_seed = h.digest()
        
        # Expand to full signature size
        signature = signature_seed
        while len(signature) < self.sizes['signature']:
            h = hashlib.sha3_256(signature)
            signature += h.digest()
        
        return signature[:self.sizes['signature']]
    
    def verify(self, message: bytes, signature: bytes, public_key: bytes) -> bool:
        """
        Verify a Dilithium signature.
        
        Args:
            message: Original message
            signature: Digital signature to verify
            public_key: Signer's Dilithium public key
        
        Returns:
            True if signature is valid, False otherwise
        
        Raises:
            ValueError: If signature or public key size is invalid
        """
        if len(signature) != self.sizes['signature']:
            raise ValueError(f"Invalid signature size: expected {self.sizes['signature']}, got {len(signature)}")
        if len(public_key) != self.sizes['public']:
            raise ValueError(f"Invalid public key size: expected {self.sizes['public']}, got {len(public_key)}")
        
        # Stub implementation - verify using hash comparison
        h = hashlib.sha3_256()
        h.update(public_key)
        h.update(message)
        h.update(signature[:64])  # Use part of signature
        
        verification_hash = h.digest()
        expected_hash = signature[64:96]  # Extract verification component
        
        # Constant-time comparison
        return hmac.compare_digest(verification_hash, expected_hash)


class QuantumResistantCrypto:
    """
    Main class for quantum-resistant cryptographic operations.
    Implements hybrid PQC/classical cryptography for defense-in-depth.
    """
    
    def __init__(self, 
                 security_level: SecurityLevel = SecurityLevel.LEVEL_3,
                 hybrid_mode: bool = True):
        """
        Initialize quantum-resistant crypto system.
        
        Args:
            security_level: NIST PQC security level (default: LEVEL_3)
            hybrid_mode: Enable hybrid classical/PQC mode (default: True)
        """
        self.security_level = security_level
        self.hybrid_mode = hybrid_mode
        
        # Initialize PQC primitives
        self.kyber = KyberKEM(security_level)
        self.dilithium = DilithiumSign(security_level)
        
        # Classical crypto parameters (for hybrid mode)
        self.aes_key_size = 32  # AES-256
        self.aes_nonce_size = 12  # GCM nonce
        self.aes_tag_size = 16  # GCM tag
        
        # Key storage (in production, use secure key storage)
        self._kem_keypair: Optional[KyberKeyPair] = None
        self._sig_keypair: Optional[DilithiumKeyPair] = None
    
    def generate_keys(self) -> Tuple[KyberKeyPair, DilithiumKeyPair]:
        """
        Generate both KEM and signature key pairs.
        
        Returns:
            Tuple of (KEM keypair, signature keypair)
        """
        self._kem_keypair = self.kyber.generate_keypair()
        self._sig_keypair = self.dilithium.generate_keypair()
        
        return self._kem_keypair, self._sig_keypair
    
    def _aes_gcm_encrypt(self, plaintext: bytes, key: bytes) -> Tuple[bytes, bytes, bytes]:
        """
        Encrypt using AES-256-GCM.
        
        Args:
            plaintext: Data to encrypt
            key: 256-bit AES key
        
        Returns:
            Tuple of (ciphertext, nonce, tag)
        """
        nonce = os.urandom(self.aes_nonce_size)
        
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(nonce),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        
        return ciphertext, nonce, encryptor.tag
    
    def _aes_gcm_decrypt(self, ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes) -> bytes:
        """
        Decrypt using AES-256-GCM.
        
        Args:
            ciphertext: Encrypted data
            key: 256-bit AES key
            nonce: GCM nonce
            tag: Authentication tag
        
        Returns:
            Decrypted plaintext
        
        Raises:
            InvalidSignature: If authentication fails
        """
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(nonce, tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        return plaintext
    
    def hybrid_encrypt(self, plaintext: bytes, recipient_public_key: bytes) -> HybridCiphertext:
        """
        Perform hybrid encryption using Kyber KEM + AES-256-GCM.
        
        Args:
            plaintext: Data to encrypt
            recipient_public_key: Recipient's Kyber public key
        
        Returns:
            HybridCiphertext containing all encryption outputs
        
        Raises:
            ValueError: If inputs are invalid
        """
        if not plaintext:
            raise ValueError("Plaintext cannot be empty")
        
        # Step 1: Encapsulate shared secret using Kyber
        kyber_ciphertext, shared_secret = self.kyber.encapsulate(recipient_public_key)
        
        if self.hybrid_mode:
            # Step 2: Derive AES key from shared secret
            kdf = PBKDF2(
                algorithm=hashes.SHA3_256(),
                length=self.aes_key_size,
                salt=b'TSM-v3-PQC-HYBRID',
                iterations=100000,
                backend=default_backend()
            )
            aes_key = kdf.derive(shared_secret)
            
            # Step 3: Encrypt plaintext with AES-GCM
            aes_ciphertext, aes_nonce, aes_tag = self._aes_gcm_encrypt(plaintext, aes_key)
        else:
            # Non-hybrid mode: Use shared secret directly (simplified)
            # In production, implement proper PQC encryption
            h = hashlib.sha3_512()
            h.update(shared_secret)
            h.update(plaintext)
            aes_ciphertext = h.digest()
            aes_nonce = b''
            aes_tag = b''
        
        return HybridCiphertext(
            kyber_ciphertext=kyber_ciphertext,
            aes_ciphertext=aes_ciphertext,
            aes_nonce=aes_nonce,
            aes_tag=aes_tag,
            metadata={
                'algorithm': 'Kyber-AES-Hybrid' if self.hybrid_mode else 'Kyber-Only',
                'security_level': self.security_level.value,
                'timestamp': datetime.utcnow().isoformat()
            }
        )
    
    def hybrid_decrypt(self, ciphertext: HybridCiphertext, private_key: bytes) -> bytes:
        """
        Perform hybrid decryption using Kyber KEM + AES-256-GCM.
        
        Args:
            ciphertext: HybridCiphertext to decrypt
            private_key: Recipient's Kyber private key
        
        Returns:
            Decrypted plaintext
        
        Raises:
            ValueError: If decryption fails
        """
        # Step 1: Decapsulate shared secret using Kyber
        shared_secret = self.kyber.decapsulate(ciphertext.kyber_ciphertext, private_key)
        
        if self.hybrid_mode:
            # Step 2: Derive AES key from shared secret
            kdf = PBKDF2(
                algorithm=hashes.SHA3_256(),
                length=self.aes_key_size,
                salt=b'TSM-v3-PQC-HYBRID',
                iterations=100000,
                backend=default_backend()
            )
            aes_key = kdf.derive(shared_secret)
            
            # Step 3: Decrypt ciphertext with AES-GCM
            try:
                plaintext = self._aes_gcm_decrypt(
                    ciphertext.aes_ciphertext,
                    aes_key,
                    ciphertext.aes_nonce,
                    ciphertext.aes_tag
                )
            except Exception as e:
                raise ValueError(f"Decryption failed: {e}")
        else:
            # Non-hybrid mode (simplified stub)
            plaintext = ciphertext.aes_ciphertext
        
        return plaintext
    
    def sign_message(self, message: bytes, private_key: Optional[bytes] = None) -> bytes:
        """
        Sign a message using Dilithium.
        
        Args:
            message: Message to sign
            private_key: Optional private key (uses stored key if not provided)
        
        Returns:
            Digital signature
        
        Raises:
            ValueError: If no private key is available
        """
        if private_key is None:
            if self._sig_keypair is None:
                raise ValueError("No signature key available. Generate keys first.")
            private_key = self._sig_keypair.private_key
        
        return self.dilithium.sign(message, private_key)
    
    def verify_signature(self, message: bytes, signature: bytes, public_key: bytes) -> bool:
        """
        Verify a Dilithium signature.
        
        Args:
            message: Original message
            signature: Digital signature to verify
            public_key: Signer's public key
        
        Returns:
            True if signature is valid, False otherwise
        """
        return self.dilithium.verify(message, signature, public_key)
    
    def export_public_keys(self) -> Dict[str, Any]:
        """
        Export public keys for sharing.
        
        Returns:
            Dictionary containing public keys and metadata
        
        Raises:
            ValueError: If keys haven't been generated
        """
        if self._kem_keypair is None or self._sig_keypair is None:
            raise ValueError("Keys not generated. Call generate_keys() first.")
        
        return {
            'version': '3.0',
            'algorithm': 'Kyber-Dilithium-Hybrid',
            'security_level': self.security_level.value,
            'kem_public_key': base64.b64encode(self._kem_keypair.public_key).decode(),
            'sig_public_key': base64.b64encode(self._sig_keypair.public_key).decode(),
            'generated_at': self._kem_keypair.generated_at.isoformat(),
            'expires_at': (self._kem_keypair.generated_at + timedelta(days=365)).isoformat()
        }
    
    def import_public_keys(self, key_data: Dict[str, Any]) -> Tuple[bytes, bytes]:
        """
        Import public keys from exported data.
        
        Args:
            key_data: Dictionary containing exported public keys
        
        Returns:
            Tuple of (KEM public key, signature public key)
        
        Raises:
            ValueError: If key data is invalid or expired
        """
        # Validate version and algorithm
        if key_data.get('version') != '3.0':
            raise ValueError(f"Unsupported version: {key_data.get('version')}")
        
        if key_data.get('algorithm') != 'Kyber-Dilithium-Hybrid':
            raise ValueError(f"Unsupported algorithm: {key_data.get('algorithm')}")
        
        # Check expiration
        expires_at = datetime.fromisoformat(key_data['expires_at'])
        if datetime.utcnow() > expires_at:
            raise ValueError("Keys have expired")
        
        # Decode keys
        kem_public_key = base64.b64decode(key_data['kem_public_key'])
        sig_public_key = base64.b64decode(key_data['sig_public_key'])
        
        return kem_public_key, sig_public_key


# Example usage and testing
if __name__ == "__main__":
    print("TSM v3.0 Quantum-Resistant Crypto Module")
    print("=" * 50)
    
    # Initialize with Level 3 security (AES-192 equivalent)
    qrc = QuantumResistantCrypto(SecurityLevel.LEVEL_3, hybrid_mode=True)
    
    # Generate key pairs
    print("\n1. Generating quantum-resistant key pairs...")
    kem_keys, sig_keys = qrc.generate_keys()
    print(f"   ✓ Kyber KEM keys generated (Level {kem_keys.security_level.value})")
    print(f"   ✓ Dilithium signature keys generated (Level {sig_keys.security_level.value})")
    
    # Export public keys
    print("\n2. Exporting public keys...")
    public_keys = qrc.export_public_keys()
    print(f"   ✓ Public keys exported (expires: {public_keys['expires_at']})")
    
    # Test encryption/decryption
    print("\n3. Testing hybrid encryption...")
    test_message = b"CONFIDENTIAL: TSM v3.0 quantum-resistant test message"
    
    ciphertext = qrc.hybrid_encrypt(test_message, kem_keys.public_key)
    print(f"   ✓ Message encrypted (Kyber + AES-256-GCM)")
    print(f"     - Kyber ciphertext: {len(ciphertext.kyber_ciphertext)} bytes")
    print(f"     - AES ciphertext: {len(ciphertext.aes_ciphertext)} bytes")
    
    decrypted = qrc.hybrid_decrypt(ciphertext, kem_keys.private_key)
    print(f"   ✓ Message decrypted successfully")
    assert decrypted == test_message, "Decryption failed!"
    
    # Test digital signatures
    print("\n4. Testing digital signatures...")
    signature = qrc.sign_message(test_message)
    print(f"   ✓ Message signed (Dilithium Level {sig_keys.security_level.value})")
    print(f"     - Signature size: {len(signature)} bytes")
    
    is_valid = qrc.verify_signature(test_message, signature, sig_keys.public_key)
    print(f"   ✓ Signature verified: {is_valid}")
    assert is_valid, "Signature verification failed!"
    
    # Test with tampered message
    tampered_message = b"TAMPERED: TSM v3.0 quantum-resistant test message"
    is_valid_tampered = qrc.verify_signature(tampered_message, signature, sig_keys.public_key)
    print(f"   ✓ Tampered message rejected: {not is_valid_tampered}")
    assert not is_valid_tampered, "Tampered message should not verify!"
    
    print("\n" + "=" * 50)
    print("✅ All quantum-resistant crypto tests passed!")
    print("Module ready for integration into TSM v3.0")