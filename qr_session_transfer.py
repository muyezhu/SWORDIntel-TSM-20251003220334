"""QR code generation logic for session transfers."""
from __future__ import annotations

import base64
import io
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import qrcode
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization


@dataclass
class TransferBundle:
    """Represents the artefacts produced for a session transfer."""

    qr_png: bytes
    json_bundle: str
    private_key: bytes
    public_key: bytes
    expires_at: int


class QRSessionTransfer:
    """Generate QR codes that transport short-lived session bootstrap data."""

    def __init__(self, expiry_seconds: int = 120) -> None:
        if expiry_seconds <= 0:
            raise ValueError("expiry_seconds must be positive")
        self.expiry_seconds = expiry_seconds

    def _generate_ephemeral_keypair(self) -> ed25519.Ed25519PrivateKey:
        return ed25519.Ed25519PrivateKey.generate()

    def _serialise_public_key(self, private_key: ed25519.Ed25519PrivateKey) -> bytes:
        public_key = private_key.public_key()
        return public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )

    def generate_transfer(self, session_metadata: Dict[str, Any], nonce: Optional[str] = None) -> TransferBundle:
        """Create a QR encoded transfer payload for ``session_metadata``.

        Args:
            session_metadata: Serializable dictionary describing the session.
            nonce: Optional externally supplied nonce for deterministic tests.

        Returns:
            A :class:`TransferBundle` containing the QR image bytes and
            accompanying metadata.
        """

        if not isinstance(session_metadata, dict):
            raise TypeError("session_metadata must be a dictionary")

        private_key = self._generate_ephemeral_keypair()
        public_key_bytes = self._serialise_public_key(private_key)
        private_key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )

        transfer_nonce = nonce or base64.urlsafe_b64encode(os.urandom(24)).decode()

        expires_at = int(time.time() + self.expiry_seconds)
        payload = {
            "session": session_metadata,
            "public_key": base64.b64encode(public_key_bytes).decode(),
            "nonce": transfer_nonce,
            "expires_at": expires_at,
        }

        json_bundle = json.dumps(payload, separators=(",", ":"), sort_keys=True)

        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q)
        qr.add_data(json_bundle)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")

        return TransferBundle(
            qr_png=buffer.getvalue(),
            json_bundle=json_bundle,
            private_key=private_key_bytes,
            public_key=public_key_bytes,
            expires_at=expires_at,
        )


__all__ = ["QRSessionTransfer", "TransferBundle"]
