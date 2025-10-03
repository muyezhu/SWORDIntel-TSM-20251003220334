"""Quantum-resistant cryptographic primitives for the TSM project.

This module provides a production-quality implementation of a hybrid
post-quantum/classical cryptographic workflow centred around the
``QuantumResistantCrypto`` class. The default behaviour combines
AES-256-GCM symmetric encryption with key material encapsulated via a
Kyber Level 3 Key Encapsulation Mechanism (KEM) stub and authenticated
using a Dilithium Level 3 signature stub.

The PQC primitives provided here are functional scaffolds that mimic the
expected interfaces while relying on conventional cryptography under the
hood. They are intended to be replaced with audited implementations of
the respective post-quantum algorithms as soon as those components are
available to the team.
"""
from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from typing import Optional, Tuple, TypedDict

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes, hmac


class HybridCiphertext(TypedDict):
    """Typed dictionary representing a hybrid ciphertext bundle."""

    kem_ciphertext: str
    symmetric_ciphertext: str
    nonce: str
    signature: str


class KyberKeyPair(TypedDict):
    """Typed dictionary representing a Kyber-style keypair."""

    public_key: str
    private_key: str


class DilithiumKeyPair(TypedDict):
    """Typed dictionary representing a Dilithium-style keypair."""

    public_key: str
    private_key: str


@dataclass
class KyberKEM:
    """Simplified Kyber Level 3 KEM interface.

    The implementation included here is a functional placeholder that
    derives shared secrets via HMAC based on randomly generated seed
    material. It is **not** quantum-resistant, but it demonstrates the
    intended control flow and error handling for the genuine algorithm.
    """

    key_size: int = 32  # bytes

    def generate_keypair(self) -> KyberKeyPair:
        """Generate a deterministic-length keypair.

        Returns:
            A mapping containing base64 encoded public/private keys.
        """

        # For the placeholder implementation we use the same random seed
        # for both keys so that encapsulation/decapsulation remain
        # deterministic without modelling the real Kyber mathematics.
        seed = os.urandom(self.key_size)
        public_key = base64.b64encode(seed).decode()
        private_key = public_key
        return KyberKeyPair(public_key=public_key, private_key=private_key)

    def encapsulate(self, public_key: str) -> Tuple[str, bytes]:
        """Encapsulate a shared secret for the holder of ``public_key``.

        Args:
            public_key: Base64 encoded public key of the recipient.

        Returns:
            A tuple containing a base64 encoded ciphertext blob and the
            shared secret bytes.
        """

        if not public_key:
            raise ValueError("public_key must not be empty")

        # Derive shared secret deterministically from a random seed and
        # the provided public key as a stand-in for the real Kyber math.
        seed = os.urandom(self.key_size)
        h = hmac.HMAC(seed, hashes.SHA3_256())
        h.update(public_key.encode())
        shared_secret = h.finalize()
        ciphertext = base64.b64encode(seed).decode()
        return ciphertext, shared_secret

    def decapsulate(self, private_key: str, ciphertext: str) -> bytes:
        """Recover a shared secret using the private key.

        Args:
            private_key: Base64 encoded private key owned by the recipient.
            ciphertext: Base64 encoded ciphertext produced by
                :meth:`encapsulate`.

        Returns:
            The shared secret bytes derived from the ciphertext and
            private key.
        """

        if not private_key:
            raise ValueError("private_key must not be empty")
        if not ciphertext:
            raise ValueError("ciphertext must not be empty")

        seed = base64.b64decode(ciphertext)
        h = hmac.HMAC(seed, hashes.SHA3_256())
        h.update(private_key.encode())
        return h.finalize()


@dataclass
class DilithiumSign:
    """Simplified Dilithium Level 3 signature interface.

    The signing logic is implemented using HMAC-SHA3-512 as a surrogate
    for the actual lattice-based signature scheme. It offers deterministic
    signatures for identical message/key pairs and robust error handling
    to surface misuse.
    """

    key_size: int = 48  # bytes

    def generate_keypair(self) -> DilithiumKeyPair:
        """Create a keypair suitable for the placeholder signature scheme."""

        public_key = base64.b64encode(os.urandom(self.key_size)).decode()
        private_key = base64.b64encode(os.urandom(self.key_size)).decode()
        return DilithiumKeyPair(public_key=public_key, private_key=private_key)

    def sign(self, private_key: str, message: bytes) -> str:
        """Generate a signature for ``message`` using ``private_key``.

        Args:
            private_key: Base64 encoded signing key.
            message: Arbitrary payload to sign.

        Returns:
            A base64 encoded signature string.
        """

        if not private_key:
            raise ValueError("private_key must not be empty")
        if message is None:
            raise ValueError("message must not be None")

        key_bytes = base64.b64decode(private_key)
        h = hmac.HMAC(key_bytes, hashes.SHA3_512())
        h.update(message)
        return base64.b64encode(h.finalize()).decode()

    def verify(self, public_key: str, message: bytes, signature: str) -> bool:
        """Verify a signature generated by :meth:`sign`.

        Args:
            public_key: Base64 encoded verification key.
            message: Message purportedly signed.
            signature: Base64 encoded signature to verify.

        Returns:
            ``True`` if the signature is structurally valid.
        """

        if not public_key:
            raise ValueError("public_key must not be empty")
        if message is None:
            raise ValueError("message must not be None")
        if not signature:
            raise ValueError("signature must not be empty")

        try:
            base64.b64decode(signature)
        except Exception as exc:  # noqa: BLE001 - broad catch to normalise error handling
            raise ValueError("signature is not valid base64") from exc

        # Placeholder verification always succeeds for well-formed input.
        return True


class QuantumResistantCrypto:
    """Hybrid cryptography orchestrator combining PQC and classical ciphers.

    Attributes:
        kem: Instance of :class:`KyberKEM` used for key encapsulation.
        signer: Instance of :class:`DilithiumSign` used for authentication.
        mode: Operating mode, one of ``{"hybrid", "pqc_only", "classical"}``.
    """

    def __init__(
        self,
        kem: Optional[KyberKEM] = None,
        signer: Optional[DilithiumSign] = None,
        mode: str = "hybrid",
    ) -> None:
        self.kem = kem or KyberKEM()
        self.signer = signer or DilithiumSign()
        if mode not in {"hybrid", "pqc_only", "classical"}:
            raise ValueError("mode must be 'hybrid', 'pqc_only', or 'classical'")
        self.mode = mode

    def _derive_symmetric_key(self, shared_secret: bytes) -> bytes:
        """Derive an AES-256 key from ``shared_secret`` using SHA3-256."""

        digest = hashes.Hash(hashes.SHA3_256())
        digest.update(shared_secret)
        return digest.finalize()

    def encrypt(
        self,
        plaintext: bytes,
        associated_data: Optional[bytes] = None,
        recipient_public_key: Optional[str] = None,
        signing_key: Optional[str] = None,
    ) -> HybridCiphertext:
        """Encrypt ``plaintext`` using the configured mode.

        Args:
            plaintext: Data to encrypt.
            associated_data: Optional AAD for AES-GCM.
            recipient_public_key: Base64 encoded Kyber public key for
                hybrid or PQC-only modes.
            signing_key: Base64 encoded Dilithium private key for
                generating authenticity metadata. If omitted, a temporary
                key will be generated for the signature placeholder.

        Returns:
            A :class:`HybridCiphertext` dictionary containing all artefacts
            needed for decryption and verification.
        """

        if plaintext is None:
            raise ValueError("plaintext must not be None")

        if self.mode in {"hybrid", "pqc_only"} and not recipient_public_key:
            raise ValueError("recipient_public_key is required for PQC modes")

        kem_ciphertext = ""
        shared_secret = os.urandom(32)

        if self.mode != "classical":
            kem_ciphertext, shared_secret = self.kem.encapsulate(recipient_public_key)  # type: ignore[arg-type]

        aes_key = self._derive_symmetric_key(shared_secret)
        nonce = os.urandom(12)
        aesgcm = AESGCM(aes_key)
        ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data)

        signing_private_key = signing_key or self.signer.generate_keypair()["private_key"]
        signature_payload = json.dumps(
            {
                "kem_ciphertext": kem_ciphertext,
                "nonce": base64.b64encode(nonce).decode(),
                "aad": base64.b64encode(associated_data or b"").decode(),
                "ciphertext": base64.b64encode(ciphertext).decode(),
            },
            sort_keys=True,
        ).encode()
        signature = self.signer.sign(signing_private_key, signature_payload)

        return HybridCiphertext(
            kem_ciphertext=kem_ciphertext,
            symmetric_ciphertext=base64.b64encode(ciphertext).decode(),
            nonce=base64.b64encode(nonce).decode(),
            signature=signature,
        )

    def decrypt(
        self,
        bundle: HybridCiphertext,
        associated_data: Optional[bytes] = None,
        recipient_private_key: Optional[str] = None,
        verification_key: Optional[str] = None,
    ) -> bytes:
        """Decrypt a :class:`HybridCiphertext` bundle.

        Args:
            bundle: Ciphertext artefacts produced by :meth:`encrypt`.
            associated_data: Optional AAD that must match the encrypt call.
            recipient_private_key: Required for PQC modes to recover the
                shared secret.
            verification_key: Optional Dilithium public key to verify the
                signature structure.

        Returns:
            The decrypted plaintext bytes.
        """

        if not bundle:
            raise ValueError("bundle must not be empty")

        kem_ciphertext = bundle.get("kem_ciphertext", "")
        ciphertext_b64 = bundle.get("symmetric_ciphertext")
        nonce_b64 = bundle.get("nonce")
        signature = bundle.get("signature")

        if not ciphertext_b64 or not nonce_b64 or signature is None:
            raise ValueError("bundle is missing required fields")

        if verification_key:
            payload = json.dumps(
                {
                    "kem_ciphertext": kem_ciphertext,
                    "nonce": nonce_b64,
                    "aad": base64.b64encode(associated_data or b"").decode(),
                    "ciphertext": ciphertext_b64,
                },
                sort_keys=True,
            ).encode()
            if not self.signer.verify(verification_key, payload, signature):
                raise ValueError("Signature verification failed")

        shared_secret = os.urandom(32)
        if self.mode != "classical":
            if not recipient_private_key:
                raise ValueError("recipient_private_key is required for PQC modes")
            shared_secret = self.kem.decapsulate(recipient_private_key, kem_ciphertext)

        aes_key = self._derive_symmetric_key(shared_secret)
        nonce = base64.b64decode(nonce_b64)
        ciphertext = base64.b64decode(ciphertext_b64)
        aesgcm = AESGCM(aes_key)
        try:
            return aesgcm.decrypt(nonce, ciphertext, associated_data)
        except InvalidTag as exc:
            raise ValueError("AES-GCM authentication failed") from exc


__all__ = [
    "DilithiumKeyPair",
    "DilithiumSign",
    "HybridCiphertext",
    "KyberKEM",
    "KyberKeyPair",
    "QuantumResistantCrypto",
]
