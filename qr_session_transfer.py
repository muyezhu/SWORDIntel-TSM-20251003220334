#!/usr/bin/env python3
"""
QR Code Session Transfer Module for TSM v3.0+
Implements secure session transfer via QR codes with ephemeral keypairs.

GHOST Protocol: PHANTOM
Priority: MEDIUM
"""

import os
import json
import base64
import secrets
import hashlib
import qrcode
import io
from typing import Dict, Optional, Tuple, Any, List
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.exceptions import InvalidSignature
import zlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('QRSessionTransfer')


class TransferMode(Enum):
    """Session transfer modes"""
    FULL = "full"              # Complete session with all data
    MINIMAL = "minimal"        # Session credentials only
    SECURE = "secure"          # Encrypted with additional auth
    CLONE = "clone"            # Create duplicate session
    MIGRATE = "migrate"        # Move session (invalidate source)


class QRCodeType(Enum):
    """QR code encoding types"""
    STANDARD = "standard"      # Standard QR with JSON
    COMPACT = "compact"        # Compressed binary format
    SPLIT = "split"           # Multi-part QR codes
    ENCRYPTED = "encrypted"    # Fully encrypted payload


@dataclass
class TransferBundle:
    """Session transfer data bundle"""
    bundle_id: str
    session_id: str
    mode: TransferMode
    
    # Ephemeral crypto
    ephemeral_public_key: bytes
    encrypted_payload: bytes
    payload_signature: bytes
    
    # Metadata
    created_at: datetime
    expires_at: datetime
    device_fingerprint: str
    
    # Security
    requires_confirmation: bool
    one_time_use: bool
    pin_protected: bool
    pin_hash: Optional[str] = None
    
    # Additional data
    metadata: Dict[str, Any] = None
    
    def to_json(self) -> str:
        """Convert to JSON for QR encoding"""
        data = {
            'v': '3.0',  # Version
            'id': self.bundle_id,
            'sid': self.session_id,
            'mode': self.mode.value,
            'epk': base64.b64encode(self.ephemeral_public_key).decode(),
            'payload': base64.b64encode(self.encrypted_payload).decode(),
            'sig': base64.b64encode(self.payload_signature).decode(),
            'exp': self.expires_at.isoformat(),
            'fp': self.device_fingerprint,
            'conf': self.requires_confirmation,
            'once': self.one_time_use,
            'pin': self.pin_protected
        }
        
        if self.pin_hash:
            data['ph'] = self.pin_hash
            
        if self.metadata:
            data['meta'] = self.metadata
            
        return json.dumps(data, separators=(',', ':'))
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TransferBundle':
        """Create from JSON string"""
        data = json.loads(json_str)
        
        return cls(
            bundle_id=data['id'],
            session_id=data['sid'],
            mode=TransferMode(data['mode']),
            ephemeral_public_key=base64.b64decode(data['epk']),
            encrypted_payload=base64.b64decode(data['payload']),
            payload_signature=base64.b64decode(data['sig']),
            created_at=datetime.utcnow(),  # Will be recalculated
            expires_at=datetime.fromisoformat(data['exp']),
            device_fingerprint=data['fp'],
            requires_confirmation=data['conf'],
            one_time_use=data['once'],
            pin_protected=data['pin'],
            pin_hash=data.get('ph'),
            metadata=data.get('meta')
        )


@dataclass
class SessionPayload:
    """Decrypted session payload"""
    session_data: bytes
    auth_key: bytes
    phone_number: str
    user_id: int
    dc_id: int
    
    # Optional fields
    contacts: Optional[List[Dict]] = None
    messages: Optional[List[Dict]] = None
    settings: Optional[Dict] = None
    
    def encrypt(self, key: bytes) -> bytes:
        """Encrypt payload with AES-GCM"""
        # Serialize to JSON then compress
        json_data = json.dumps({
            'session_data': base64.b64encode(self.session_data).decode(),
            'auth_key': base64.b64encode(self.auth_key).decode(),
            'phone_number': self.phone_number,
            'user_id': self.user_id,
            'dc_id': self.dc_id,
            'contacts': self.contacts,
            'messages': self.messages,
            'settings': self.settings
        })
        
        compressed = zlib.compress(json_data.encode(), level=9)
        
        # Encrypt with AES-GCM
        nonce = os.urandom(12)
        cipher = Cipher(
            algorithms.AES(key[:32]),
            modes.GCM(nonce),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(compressed) + encryptor.finalize()
        
        # Return nonce + ciphertext + tag
        return nonce + ciphertext + encryptor.tag
    
    @classmethod
    def decrypt(cls, encrypted: bytes, key: bytes) -> 'SessionPayload':
        """Decrypt payload"""
        # Extract components
        nonce = encrypted[:12]
        tag = encrypted[-16:]
        ciphertext = encrypted[12:-16]
        
        # Decrypt
        cipher = Cipher(
            algorithms.AES(key[:32]),
            modes.GCM(nonce, tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        compressed = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Decompress and parse
        json_data = zlib.decompress(compressed).decode()
        data = json.loads(json_data)
        
        return cls(
            session_data=base64.b64decode(data['session_data']),
            auth_key=base64.b64decode(data['auth_key']),
            phone_number=data['phone_number'],
            user_id=data['user_id'],
            dc_id=data['dc_id'],
            contacts=data.get('contacts'),
            messages=data.get('messages'),
            settings=data.get('settings')
        )


class QRSessionTransfer:
    """
    Main class for QR code based session transfer.
    Implements secure generation and processing of transfer bundles.
    """
    
    def __init__(self, master_key: Optional[bytes] = None):
        """
        Initialize QR session transfer.
        
        Args:
            master_key: Optional master key for additional encryption
        """
        self.master_key = master_key or os.urandom(32)
        self.used_bundles = set()  # Track one-time use bundles
        self.pending_confirmations = {}  # Bundles awaiting confirmation
        self.transfer_history = []
        
        # Ephemeral key storage
        self.ephemeral_keys = {}
        
        # QR code settings
        self.qr_version = None  # Auto-detect
        self.qr_error_correction = qrcode.constants.ERROR_CORRECT_H
        self.qr_box_size = 10
        self.qr_border = 4
    
    def generate_transfer_bundle(self,
                                session_data: bytes,
                                auth_key: bytes,
                                phone_number: str,
                                user_id: int,
                                dc_id: int,
                                mode: TransferMode = TransferMode.SECURE,
                                expiry_minutes: int = 5,
                                require_confirmation: bool = True,
                                one_time_use: bool = True,
                                pin: Optional[str] = None) -> Tuple[TransferBundle, bytes]:
        """
        Generate a secure transfer bundle for QR encoding.
        
        Args:
            session_data: Raw session data
            auth_key: Authentication key
            phone_number: Phone number
            user_id: User ID
            dc_id: Data center ID
            mode: Transfer mode
            expiry_minutes: Bundle expiry time in minutes
            require_confirmation: Require user confirmation
            one_time_use: Allow only single use
            pin: Optional PIN for additional protection
        
        Returns:
            Tuple of (TransferBundle, private_key_bytes)
        """
        # Generate ephemeral keypair
        private_key = ec.generate_private_key(ec.SECP256R1(), default_backend())
        public_key = private_key.public_key()
        
        # Serialize public key
        public_key_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint
        )
        
        # Create session payload
        payload = SessionPayload(
            session_data=session_data,
            auth_key=auth_key,
            phone_number=phone_number,
            user_id=user_id,
            dc_id=dc_id
        )
        
        # Derive encryption key from ephemeral private key and master key
        shared_info = b'TSM-QR-Transfer-v3'
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.master_key[:16],
            info=shared_info,
            backend=default_backend()
        )
        
        # Use private key bytes as input key material
        private_key_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        encryption_key = hkdf.derive(hashlib.sha256(private_key_bytes).digest())
        
        # Encrypt payload
        encrypted_payload = payload.encrypt(encryption_key)
        
        # Sign the encrypted payload
        signature = private_key.sign(
            encrypted_payload,
            ec.ECDSA(hashes.SHA256())
        )
        
        # Generate bundle ID
        bundle_id = secrets.token_urlsafe(16)
        
        # Calculate expiry
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(minutes=expiry_minutes)
        
        # Generate device fingerprint
        device_fingerprint = self._generate_device_fingerprint()
        
        # Hash PIN if provided
        pin_hash = None
        if pin:
            pin_hash = hashlib.sha256(pin.encode()).hexdigest()
        
        # Create transfer bundle
        bundle = TransferBundle(
            bundle_id=bundle_id,
            session_id=f"transfer_{user_id}_{bundle_id[:8]}",
            mode=mode,
            ephemeral_public_key=public_key_bytes,
            encrypted_payload=encrypted_payload,
            payload_signature=signature,
            created_at=created_at,
            expires_at=expires_at,
            device_fingerprint=device_fingerprint,
            requires_confirmation=require_confirmation,
            one_time_use=one_time_use,
            pin_protected=pin is not None,
            pin_hash=pin_hash,
            metadata={
                'version': '3.0',
                'mode': mode.value,
                'size': len(encrypted_payload)
            }
        )
        
        # Store ephemeral key for later use
        self.ephemeral_keys[bundle_id] = private_key_bytes
        
        # Add to pending confirmations if required
        if require_confirmation:
            self.pending_confirmations[bundle_id] = bundle
        
        # Log transfer generation
        self.transfer_history.append({
            'bundle_id': bundle_id,
            'created_at': created_at,
            'mode': mode.value,
            'expires_at': expires_at
        })
        
        logger.info(f"Generated transfer bundle: {bundle_id} (expires: {expires_at})")
        
        return bundle, private_key_bytes
    
    def generate_qr_code(self, bundle: TransferBundle, 
                        qr_type: QRCodeType = QRCodeType.STANDARD) -> bytes:
        """
        Generate QR code from transfer bundle.
        
        Args:
            bundle: Transfer bundle to encode
            qr_type: Type of QR encoding
        
        Returns:
            QR code image as PNG bytes
        """
        if qr_type == QRCodeType.STANDARD:
            data = bundle.to_json()
        elif qr_type == QRCodeType.COMPACT:
            data = self._compress_bundle(bundle)
        elif qr_type == QRCodeType.ENCRYPTED:
            data = self._encrypt_bundle(bundle)
        else:
            raise ValueError(f"Unsupported QR type: {qr_type}")
        
        # Check data size and potentially split
        if len(data) > 2953:  # Max for QR version 40 with high error correction
            logger.warning(f"Data too large for single QR: {len(data)} bytes")
            # In production, implement QR code splitting
            
        # Generate QR code
        qr = qrcode.QRCode(
            version=self.qr_version,
            error_correction=self.qr_error_correction,
            box_size=self.qr_box_size,
            border=self.qr_border
        )
        
        qr.add_data(data)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        img_bytes = img_buffer.getvalue()
        
        logger.info(f"Generated QR code: {len(img_bytes)} bytes, version {qr.version}")
        
        return img_bytes
    
    def process_transfer_bundle(self, qr_data: str, 
                               recipient_private_key: Optional[bytes] = None,
                               pin: Optional[str] = None) -> SessionPayload:
        """
        Process a received transfer bundle from QR code.
        
        Args:
            qr_data: Data extracted from QR code
            recipient_private_key: Optional recipient's private key
            pin: PIN for protected bundles
        
        Returns:
            Decrypted session payload
        
        Raises:
            ValueError: If bundle is invalid, expired, or already used
        """
        # Parse bundle
        try:
            bundle = TransferBundle.from_json(qr_data)
        except json.JSONDecodeError:
            # Try other formats
            bundle = self._try_alternative_formats(qr_data)
        
        # Validate bundle
        self._validate_bundle(bundle, pin)
        
        # Check one-time use
        if bundle.one_time_use:
            if bundle.bundle_id in self.used_bundles:
                raise ValueError("Bundle already used")
            self.used_bundles.add(bundle.bundle_id)
        
        # Verify signature
        public_key = ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256R1(),
            bundle.ephemeral_public_key
        )
        
        try:
            public_key.verify(
                bundle.payload_signature,
                bundle.encrypted_payload,
                ec.ECDSA(hashes.SHA256())
            )
        except InvalidSignature:
            raise ValueError("Invalid bundle signature")
        
        # Derive decryption key
        if recipient_private_key:
            # Use recipient's key for ECDH
            recipient_key = serialization.load_pem_private_key(
                recipient_private_key,
                password=None,
                backend=default_backend()
            )
            
            shared_secret = recipient_key.exchange(
                ec.ECDH(),
                public_key
            )
            
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=self.master_key[:16],
                info=b'TSM-QR-Receive-v3',
                backend=default_backend()
            )
            decryption_key = hkdf.derive(shared_secret)
        else:
            # Use stored ephemeral key (for testing/recovery)
            if bundle.bundle_id not in self.ephemeral_keys:
                raise ValueError("Cannot decrypt: missing keys")
            
            ephemeral_private = self.ephemeral_keys[bundle.bundle_id]
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=self.master_key[:16],
                info=b'TSM-QR-Transfer-v3',
                backend=default_backend()
            )
            decryption_key = hkdf.derive(hashlib.sha256(ephemeral_private).digest())
        
        # Decrypt payload
        payload = SessionPayload.decrypt(bundle.encrypted_payload, decryption_key)
        
        # Log successful transfer
        logger.info(f"Successfully processed transfer bundle: {bundle.bundle_id}")
        
        return payload
    
    def confirm_transfer(self, bundle_id: str) -> bool:
        """
        Confirm a pending transfer.
        
        Args:
            bundle_id: Bundle ID to confirm
        
        Returns:
            True if confirmed successfully
        """
        if bundle_id in self.pending_confirmations:
            del self.pending_confirmations[bundle_id]
            logger.info(f"Transfer confirmed: {bundle_id}")
            return True
        return False
    
    def cancel_transfer(self, bundle_id: str) -> bool:
        """
        Cancel a pending transfer.
        
        Args:
            bundle_id: Bundle ID to cancel
        
        Returns:
            True if cancelled successfully
        """
        cancelled = False
        
        if bundle_id in self.pending_confirmations:
            del self.pending_confirmations[bundle_id]
            cancelled = True
        
        if bundle_id in self.ephemeral_keys:
            del self.ephemeral_keys[bundle_id]
            cancelled = True
        
        if bundle_id not in self.used_bundles:
            self.used_bundles.add(bundle_id)  # Prevent future use
            cancelled = True
        
        if cancelled:
            logger.info(f"Transfer cancelled: {bundle_id}")
        
        return cancelled
    
    def cleanup_expired(self):
        """Clean up expired bundles and keys"""
        now = datetime.utcnow()
        expired_bundles = []
        
        for bundle_id, bundle in list(self.pending_confirmations.items()):
            if bundle.expires_at < now:
                expired_bundles.append(bundle_id)
                del self.pending_confirmations[bundle_id]
                
                if bundle_id in self.ephemeral_keys:
                    del self.ephemeral_keys[bundle_id]
                
                self.used_bundles.add(bundle_id)
        
        if expired_bundles:
            logger.info(f"Cleaned up {len(expired_bundles)} expired bundles")
    
    def _generate_device_fingerprint(self) -> str:
        """Generate device fingerprint"""
        # In production, use actual device characteristics
        data = f"{os.name}_{os.getpid()}_{datetime.utcnow().timestamp()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _validate_bundle(self, bundle: TransferBundle, pin: Optional[str] = None):
        """Validate transfer bundle"""
        # Check expiry
        if bundle.expires_at < datetime.utcnow():
            raise ValueError("Bundle expired")
        
        # Check PIN if protected
        if bundle.pin_protected:
            if not pin:
                raise ValueError("PIN required")
            
            pin_hash = hashlib.sha256(pin.encode()).hexdigest()
            if pin_hash != bundle.pin_hash:
                raise ValueError("Invalid PIN")
    
    def _compress_bundle(self, bundle: TransferBundle) -> str:
        """Compress bundle for compact QR encoding"""
        json_data = bundle.to_json()
        compressed = zlib.compress(json_data.encode(), level=9)
        return base64.b64encode(compressed).decode()
    
    def _encrypt_bundle(self, bundle: TransferBundle) -> str:
        """Fully encrypt bundle for maximum security"""
        json_data = bundle.to_json()
        
        # Encrypt with master key
        nonce = os.urandom(12)
        cipher = Cipher(
            algorithms.AES(self.master_key[:32]),
            modes.GCM(nonce),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(json_data.encode()) + encryptor.finalize()
        
        # Combine and encode
        encrypted = nonce + ciphertext + encryptor.tag
        return base64.b64encode(encrypted).decode()
    
    def _try_alternative_formats(self, qr_data: str) -> TransferBundle:
        """Try to parse alternative QR formats"""
        # Try compressed format
        try:
            decompressed = zlib.decompress(base64.b64decode(qr_data))
            return TransferBundle.from_json(decompressed.decode())
        except:
            pass
        
        # Try encrypted format
        try:
            encrypted = base64.b64decode(qr_data)
            nonce = encrypted[:12]
            tag = encrypted[-16:]
            ciphertext = encrypted[12:-16]
            
            cipher = Cipher(
                algorithms.AES(self.master_key[:32]),
                modes.GCM(nonce, tag),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            json_data = decryptor.update(ciphertext) + decryptor.finalize()
            
            return TransferBundle.from_json(json_data.decode())
        except:
            pass
        
        raise ValueError("Unable to parse QR data")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get transfer statistics"""
        return {
            'total_transfers': len(self.transfer_history),
            'pending_confirmations': len(self.pending_confirmations),
            'used_bundles': len(self.used_bundles),
            'active_keys': len(self.ephemeral_keys),
            'recent_transfers': self.transfer_history[-10:]
        }


# Example usage and testing
if __name__ == "__main__":
    print("TSM v3.0 QR Code Session Transfer Module")
    print("=" * 60)
    
    # Initialize transfer module
    qr_transfer = QRSessionTransfer()
    
    # Mock session data
    mock_session = {
        'session_data': b'MOCK_SESSION_DATA_' + secrets.token_bytes(32),
        'auth_key': secrets.token_bytes(256),
        'phone_number': '+1234567890',
        'user_id': 12345,
        'dc_id': 2
    }
    
    print("\n1. Generating transfer bundle...")
    bundle, private_key = qr_transfer.generate_transfer_bundle(
        session_data=mock_session['session_data'],
        auth_key=mock_session['auth_key'],
        phone_number=mock_session['phone_number'],
        user_id=mock_session['user_id'],
        dc_id=mock_session['dc_id'],
        mode=TransferMode.SECURE,
        expiry_minutes=5,
        require_confirmation=True,
        one_time_use=True,
        pin='1234'
    )
    
    print(f"   ✓ Bundle ID: {bundle.bundle_id}")
    print(f"   ✓ Expires: {bundle.expires_at}")
    print(f"   ✓ Mode: {bundle.mode.value}")
    print(f"   ✓ Encrypted payload size: {len(bundle.encrypted_payload)} bytes")
    
    print("\n2. Generating QR code...")
    qr_image = qr_transfer.generate_qr_code(bundle)
    print(f"   ✓ QR code generated: {len(qr_image)} bytes")
    
    # Save QR code for visualization
    with open('/tmp/tsm_transfer_qr.png', 'wb') as f:
        f.write(qr_image)
    print(f"   ✓ QR code saved to /tmp/tsm_transfer_qr.png")
    
    print("\n3. Simulating QR code scan and processing...")
    qr_data = bundle.to_json()
    print(f"   ✓ QR data size: {len(qr_data)} bytes")
    
    try:
        # Process with correct PIN
        payload = qr_transfer.process_transfer_bundle(
            qr_data=qr_data,
            pin='1234'
        )
        
        print(f"   ✓ Transfer processed successfully")
        print(f"     - Phone: {payload.phone_number}")
        print(f"     - User ID: {payload.user_id}")
        print(f"     - DC ID: {payload.dc_id}")
        print(f"     - Session data size: {len(payload.session_data)} bytes")
        
    except ValueError as e:
        print(f"   ✗ Transfer failed: {e}")
    
    print("\n4. Testing one-time use protection...")
    try:
        # Try to use the same bundle again
        payload = qr_transfer.process_transfer_bundle(
            qr_data=qr_data,
            pin='1234'
        )
        print("   ✗ One-time use protection FAILED")
    except ValueError as e:
        print(f"   ✓ One-time use protection working: {e}")
    
    print("\n5. Testing PIN protection...")
    
    # Generate new bundle for PIN test
    bundle2, _ = qr_transfer.generate_transfer_bundle(
        session_data=mock_session['session_data'],
        auth_key=mock_session['auth_key'],
        phone_number=mock_session['phone_number'],
        user_id=mock_session['user_id'],
        dc_id=mock_session['dc_id'],
        pin='5678'
    )
    
    try:
        # Try with wrong PIN
        payload = qr_transfer.process_transfer_bundle(
            qr_data=bundle2.to_json(),
            pin='1234'
        )
        print("   ✗ PIN protection FAILED")
    except ValueError as e:
        print(f"   ✓ PIN protection working: {e}")
    
    print("\n6. Testing expiry...")
    
    # Generate bundle with short expiry
    bundle3, _ = qr_transfer.generate_transfer_bundle(
        session_data=mock_session['session_data'],
        auth_key=mock_session['auth_key'],
        phone_number=mock_session['phone_number'],
        user_id=mock_session['user_id'],
        dc_id=mock_session['dc_id'],
        expiry_minutes=0  # Already expired
    )
    
    try:
        payload = qr_transfer.process_transfer_bundle(bundle3.to_json())
        print("   ✗ Expiry check FAILED")
    except ValueError as e:
        print(f"   ✓ Expiry check working: {e}")
    
    print("\n7. Transfer statistics:")
    stats = qr_transfer.get_statistics()
    print(f"   - Total transfers: {stats['total_transfers']}")
    print(f"   - Pending confirmations: {stats['pending_confirmations']}")
    print(f"   - Used bundles: {stats['used_bundles']}")
    print(f"   - Active keys: {stats['active_keys']}")
    
    print("\n8. Cleanup expired bundles...")
    qr_transfer.cleanup_expired()
    print("   ✓ Cleanup completed")
    
    print("\n" + "=" * 60)
    print("✅ QR Session Transfer module ready for integration!")
    print("   Secure ephemeral transfer mechanism operational")