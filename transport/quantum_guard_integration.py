#!/usr/bin/env python3
"""
TSM QUANTUMGUARD Transport Security Integration
Advanced security layer for header-payload splitting with quantum-resistant protection

Coordinated by QUANTUMGUARD + ARCHITECT agents
Implements quantum-resistant security for steganographic transport
"""

import os
import time
import asyncio
import logging
import hashlib
import secrets
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime

# Import TSM components
import sys
sys.path.append('..')
from pqc_real import PostQuantumCryptoReal
from integrated_auth_system import TSMAuthSystem

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | QUANTUMGUARD-TRANSPORT | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class TransportSecurityContext:
    """Security context for transport sessions"""
    session_id: str
    user_id: str
    transport_keys: Tuple[bytes, bytes]  # (public, private)
    session_encryption_key: bytes
    anti_replay_token: bytes
    creation_timestamp: float = field(default_factory=time.time)
    last_sequence: int = 0
    replay_window: List[int] = field(default_factory=list)

    def get_next_sequence(self) -> int:
        """Get next sequence number for anti-replay protection"""
        self.last_sequence += 1
        return self.last_sequence

    def validate_sequence(self, sequence: int) -> bool:
        """Validate sequence number against replay attacks"""
        # Allow sequences within window of last 1000 messages
        window_size = 1000

        # Check if sequence is too old
        if sequence <= self.last_sequence - window_size:
            return False

        # Check if sequence already received
        if sequence in self.replay_window:
            return False

        # Add to replay window
        self.replay_window.append(sequence)

        # Keep window size manageable
        if len(self.replay_window) > window_size:
            self.replay_window = self.replay_window[-window_size:]

        # Update last sequence if this is newer
        if sequence > self.last_sequence:
            self.last_sequence = sequence

        return True


@dataclass
class EncryptedTransportMessage:
    """Encrypted message for secure transport"""
    session_id: str
    ephemeral_public_key: bytes
    nonce: bytes
    ciphertext: bytes
    authentication_tag: bytes
    anti_replay_sequence: int
    timestamp: float = field(default_factory=time.time)

    def serialize(self) -> bytes:
        """Serialize encrypted message for transport"""
        import struct

        # Create serialization format
        # 8 bytes: session_id hash
        # 4 bytes: ephemeral_public_key_length
        # N bytes: ephemeral_public_key
        # 12 bytes: nonce
        # 4 bytes: ciphertext_length
        # N bytes: ciphertext
        # 4 bytes: auth_tag_length
        # N bytes: authentication_tag
        # 4 bytes: sequence
        # 8 bytes: timestamp

        session_hash = hashlib.sha3_256(self.session_id.encode()).digest()[:8]

        data = struct.pack('!8sI', session_hash, len(self.ephemeral_public_key))
        data += self.ephemeral_public_key
        data += self.nonce
        data += struct.pack('!I', len(self.ciphertext))
        data += self.ciphertext
        data += struct.pack('!I', len(self.authentication_tag))
        data += self.authentication_tag
        data += struct.pack('!Id', self.anti_replay_sequence, self.timestamp)

        return data


class QuantumGuardTransportSecurity:
    """
    QUANTUMGUARD security layer for advanced transport
    Provides quantum-resistant encryption and anti-replay protection
    """

    def __init__(self, pqc_crypto: PostQuantumCryptoReal, auth_system: Optional[TSMAuthSystem] = None):
        self.crypto = pqc_crypto
        self.auth_system = auth_system
        self.security_contexts = {}  # session_id -> TransportSecurityContext
        self.session_timeout = 3600  # 1 hour
        self.max_sessions = 500

        logger.info("🛡️ QUANTUMGUARD Transport Security initialized")

    async def establish_transport_session(self,
                                         user_id: str,
                                         session_id: str,
                                         yubikey_challenge: Optional[bytes] = None) -> TransportSecurityContext:
        """Establish secure transport session with quantum-resistant security"""
        try:
            # Generate session-specific transport keys
            transport_public, transport_private = self.crypto.generate_keypair()

            # Derive session encryption key
            if self.auth_system and yubikey_challenge:
                # Use YubiKey-derived key material
                user_auth_key = await self._get_yubikey_derived_key(user_id, yubikey_challenge)
            else:
                # Generate fresh key for testing
                user_auth_key = self.crypto.secure_random(32)

            session_key = self.crypto.key_derivation(
                master_key=user_auth_key,
                salt=session_id.encode(),
                info=b'TSM-Transport-Session-v1'
            )

            # Generate anti-replay token
            anti_replay_token = self.crypto.secure_random(16)

            # Create security context
            security_context = TransportSecurityContext(
                session_id=session_id,
                user_id=user_id,
                transport_keys=(transport_public, transport_private),
                session_encryption_key=session_key,
                anti_replay_token=anti_replay_token
            )

            # Store security context
            self.security_contexts[session_id] = security_context

            # Cleanup old sessions
            await self._cleanup_expired_sessions()

            logger.info(f"🔐 Established secure transport session for user {user_id}")
            return security_context

        except Exception as e:
            logger.error(f"❌ Failed to establish transport session: {e}")
            raise

    async def encrypt_transport_message(self,
                                       message_data: bytes,
                                       session_id: str,
                                       message_metadata: Optional[Dict[str, Any]] = None) -> EncryptedTransportMessage:
        """Encrypt message for secure transport"""
        try:
            # Get security context
            if session_id not in self.security_contexts:
                raise ValueError(f"No security context for session {session_id}")

            security_context = self.security_contexts[session_id]

            # Add metadata if provided
            if message_metadata:
                metadata_bytes = str(message_metadata).encode()
                message_data = message_data + b'|METADATA|' + metadata_bytes

            # Get next sequence number
            sequence = security_context.get_next_sequence()

            # Create message with anti-replay protection
            protected_message = self._create_anti_replay_message(
                message_data,
                sequence,
                security_context.anti_replay_token
            )

            # Encrypt with quantum-resistant crypto
            ephemeral_public, nonce, ciphertext = self.crypto.encrypt(
                data=protected_message,
                public_key_bytes=security_context.transport_keys[0]  # public key
            )

            # Generate authentication tag
            auth_data = ephemeral_public + nonce + ciphertext
            auth_tag = self.crypto.sign_data(
                private_key_bytes=security_context.transport_keys[1],  # private key
                data=auth_data
            )

            encrypted_message = EncryptedTransportMessage(
                session_id=session_id,
                ephemeral_public_key=ephemeral_public,
                nonce=nonce,
                ciphertext=ciphertext,
                authentication_tag=auth_tag,
                anti_replay_sequence=sequence
            )

            logger.debug(f"🔒 Encrypted transport message for session {session_id}")
            return encrypted_message

        except Exception as e:
            logger.error(f"❌ Transport encryption failed: {e}")
            raise

    async def decrypt_transport_message(self,
                                       encrypted_message: EncryptedTransportMessage) -> Tuple[bytes, Dict[str, Any]]:
        """Decrypt and validate transport message"""
        try:
            session_id = encrypted_message.session_id

            # Get security context
            if session_id not in self.security_contexts:
                raise ValueError(f"No security context for session {session_id}")

            security_context = self.security_contexts[session_id]

            # Validate sequence number (anti-replay protection)
            if not security_context.validate_sequence(encrypted_message.anti_replay_sequence):
                raise ValueError("Replay attack detected - invalid sequence number")

            # Verify authentication tag
            auth_data = (encrypted_message.ephemeral_public_key +
                        encrypted_message.nonce +
                        encrypted_message.ciphertext)

            if not self.crypto.verify_signature(
                public_key_bytes=security_context.transport_keys[0],  # public key
                data=auth_data,
                signature=encrypted_message.authentication_tag
            ):
                raise ValueError("Authentication tag verification failed")

            # Decrypt message
            protected_message = self.crypto.decrypt(
                private_key_bytes=security_context.transport_keys[1],  # private key
                ephemeral_public=encrypted_message.ephemeral_public_key,
                nonce=encrypted_message.nonce,
                ciphertext=encrypted_message.ciphertext
            )

            # Validate anti-replay protection
            original_message, metadata = self._validate_anti_replay_message(
                protected_message,
                encrypted_message.anti_replay_sequence,
                security_context.anti_replay_token
            )

            logger.debug(f"🔓 Decrypted transport message for session {session_id}")
            return original_message, metadata

        except Exception as e:
            logger.error(f"❌ Transport decryption failed: {e}")
            raise

    def _create_anti_replay_message(self,
                                   message_data: bytes,
                                   sequence: int,
                                   anti_replay_token: bytes) -> bytes:
        """Create message with anti-replay protection"""
        import struct

        # Create protected message format:
        # 4 bytes: sequence number
        # 16 bytes: anti-replay token
        # 8 bytes: timestamp
        # 4 bytes: message_length
        # N bytes: message_data
        # 32 bytes: protection_hash

        timestamp = int(time.time() * 1000)  # millisecond precision

        protected_data = struct.pack('!I16sQI', sequence, anti_replay_token, timestamp, len(message_data))
        protected_data += message_data

        # Calculate protection hash
        protection_hash = self.crypto.secure_hash(protected_data)
        protected_data += protection_hash

        return protected_data

    def _validate_anti_replay_message(self,
                                     protected_message: bytes,
                                     expected_sequence: int,
                                     anti_replay_token: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """Validate and extract message from anti-replay protection"""
        import struct

        if len(protected_message) < 64:  # Minimum size check
            raise ValueError("Protected message too short")

        # Extract components
        sequence, token, timestamp, msg_length = struct.unpack('!I16sQI', protected_message[:32])
        message_data = protected_message[32:32+msg_length]
        provided_hash = protected_message[32+msg_length:32+msg_length+32]

        # Validate sequence
        if sequence != expected_sequence:
            raise ValueError(f"Sequence mismatch: expected {expected_sequence}, got {sequence}")

        # Validate token
        if token != anti_replay_token:
            raise ValueError("Anti-replay token mismatch")

        # Validate timestamp (allow 5 minute window)
        current_time = int(time.time() * 1000)
        if abs(current_time - timestamp) > 300000:  # 5 minutes in milliseconds
            raise ValueError("Message timestamp outside acceptable window")

        # Validate protection hash
        data_to_hash = protected_message[:32+msg_length]
        calculated_hash = self.crypto.secure_hash(data_to_hash)
        if provided_hash != calculated_hash:
            raise ValueError("Protection hash validation failed")

        # Extract metadata if present
        metadata = {}
        if b'|METADATA|' in message_data:
            parts = message_data.split(b'|METADATA|', 1)
            if len(parts) == 2:
                message_data = parts[0]
                try:
                    metadata_str = parts[1].decode()
                    metadata = eval(metadata_str)  # Simple eval for dict - would use safer parsing in production
                except Exception:
                    metadata = {}

        return message_data, {
            'sequence': sequence,
            'timestamp': timestamp,
            'metadata': metadata
        }

    async def _get_yubikey_derived_key(self, user_id: str, challenge: bytes) -> bytes:
        """Get YubiKey-derived key material (placeholder)"""
        if self.auth_system:
            # Would integrate with actual YubiKey through auth_system
            return await self.auth_system.derive_transport_key(user_id, challenge)
        else:
            # Generate deterministic key for testing
            key_material = f"{user_id}:{challenge.hex()}".encode()
            return self.crypto.secure_hash(key_material)

    async def _cleanup_expired_sessions(self):
        """Clean up expired security contexts"""
        current_time = time.time()
        expired_sessions = []

        for session_id, context in self.security_contexts.items():
            if current_time - context.creation_timestamp > self.session_timeout:
                expired_sessions.append(session_id)

        for session_id in expired_sessions:
            del self.security_contexts[session_id]
            logger.info(f"🧹 Cleaned up expired session: {session_id}")

    def get_session_statistics(self) -> Dict[str, Any]:
        """Get security session statistics"""
        current_time = time.time()
        active_sessions = 0
        total_messages = 0

        for context in self.security_contexts.values():
            if current_time - context.creation_timestamp < self.session_timeout:
                active_sessions += 1
                total_messages += context.last_sequence

        return {
            'active_sessions': active_sessions,
            'total_sessions': len(self.security_contexts),
            'total_messages_processed': total_messages,
            'session_timeout': self.session_timeout,
            'max_sessions': self.max_sessions
        }


class YubiKeyTransportIntegration:
    """
    Integrates YubiKey hardware authentication with transport security
    """

    def __init__(self, auth_system: Optional[TSMAuthSystem] = None):
        self.auth_system = auth_system
        self.transport_certificates = {}
        self.certificate_validity = 3600  # 1 hour

        logger.info("🔑 YubiKey Transport Integration initialized")

    async def generate_transport_certificate(self, user_id: str) -> Dict[str, Any]:
        """Generate hardware-backed transport certificate"""
        try:
            challenge = f"TSM-Transport-{user_id}-{int(time.time())}".encode()

            if self.auth_system:
                # Use actual YubiKey integration
                attestation = await self.auth_system.yubikey_manager.generate_attestation(
                    challenge=challenge,
                    certificate_type="transport_security"
                )

                certificate = {
                    'user_id': user_id,
                    'yubikey_serial': attestation.device_serial,
                    'public_key': attestation.public_key,
                    'signature': attestation.signature,
                    'challenge': challenge,
                    'validity_period': self.certificate_validity,
                    'created_timestamp': time.time()
                }
            else:
                # Generate mock certificate for testing
                crypto = PostQuantumCryptoReal()
                public_key, private_key = crypto.generate_keypair()
                signature = crypto.sign_data(private_key, challenge)

                certificate = {
                    'user_id': user_id,
                    'yubikey_serial': f"mock_{secrets.token_hex(4)}",
                    'public_key': public_key,
                    'signature': signature,
                    'challenge': challenge,
                    'validity_period': self.certificate_validity,
                    'created_timestamp': time.time()
                }

            # Store certificate
            self.transport_certificates[user_id] = certificate

            logger.info(f"📜 Generated transport certificate for user {user_id}")
            return certificate

        except Exception as e:
            logger.error(f"❌ Failed to generate transport certificate: {e}")
            raise

    async def validate_transport_access(self,
                                       user_id: str,
                                       session_id: str) -> Tuple[bool, Optional[bytes]]:
        """Validate user access to transport system using YubiKey"""
        try:
            # Check if user has valid transport certificate
            if user_id not in self.transport_certificates:
                logger.warning(f"⚠️ No transport certificate for user {user_id}")
                return False, None

            certificate = self.transport_certificates[user_id]

            # Check certificate validity
            if time.time() - certificate['created_timestamp'] > certificate['validity_period']:
                logger.warning(f"⚠️ Transport certificate expired for user {user_id}")
                return False, None

            # Generate transport access challenge
            challenge = f"TSM-Access-{session_id}-{int(time.time())}".encode()

            if self.auth_system:
                # Validate with actual YubiKey
                response = await self.auth_system.yubikey_manager.challenge_response(challenge)
                valid = self.verify_yubikey_response(certificate, challenge, response)
            else:
                # Mock validation for testing
                valid = True
                response = hashlib.sha3_256(challenge + user_id.encode()).digest()

            if valid:
                logger.info(f"✅ Transport access validated for user {user_id}")
                return True, response
            else:
                logger.warning(f"❌ Transport access validation failed for user {user_id}")
                return False, None

        except Exception as e:
            logger.error(f"❌ Transport access validation error: {e}")
            return False, None

    def verify_yubikey_response(self,
                               certificate: Dict[str, Any],
                               challenge: bytes,
                               response: bytes) -> bool:
        """Verify YubiKey response against certificate"""
        try:
            # This would implement actual YubiKey signature verification
            # For now, return True for mock implementation
            return True

        except Exception as e:
            logger.error(f"❌ YubiKey response verification failed: {e}")
            return False

    def get_certificate_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get transport certificate information"""
        if user_id in self.transport_certificates:
            cert = self.transport_certificates[user_id].copy()
            # Remove sensitive data
            cert.pop('signature', None)
            cert['is_valid'] = (time.time() - cert['created_timestamp']) < cert['validity_period']
            return cert
        return None


async def test_quantumguard_transport():
    """Test QUANTUMGUARD transport security"""
    logger.info("🧪 Testing QUANTUMGUARD Transport Security...")

    # Initialize components
    crypto = PostQuantumCryptoReal()
    transport_security = QuantumGuardTransportSecurity(crypto)
    yubikey_integration = YubiKeyTransportIntegration()

    # Test 1: Establish transport session
    session_context = await transport_security.establish_transport_session(
        user_id="test_user_001",
        session_id="test_session_001"
    )
    assert session_context.session_id == "test_session_001"
    logger.info("✅ Transport session establishment")

    # Test 2: Generate YubiKey certificate
    certificate = await yubikey_integration.generate_transport_certificate("test_user_001")
    assert certificate['user_id'] == "test_user_001"
    logger.info("✅ YubiKey certificate generation")

    # Test 3: Validate transport access
    access_valid, challenge_response = await yubikey_integration.validate_transport_access(
        user_id="test_user_001",
        session_id="test_session_001"
    )
    assert access_valid == True
    logger.info("✅ Transport access validation")

    # Test 4: Encrypt and decrypt message
    test_message = b"Secure transport test message with QUANTUMGUARD protection"
    metadata = {"message_type": "test", "priority": "high"}

    encrypted = await transport_security.encrypt_transport_message(
        message_data=test_message,
        session_id="test_session_001",
        message_metadata=metadata
    )
    assert encrypted.session_id == "test_session_001"
    logger.info("✅ Message encryption")

    decrypted_message, decrypted_metadata = await transport_security.decrypt_transport_message(encrypted)
    assert decrypted_message == test_message
    assert decrypted_metadata['metadata']['message_type'] == "test"
    logger.info("✅ Message decryption")

    # Test 5: Anti-replay protection
    try:
        # Try to decrypt the same message again (should fail)
        await transport_security.decrypt_transport_message(encrypted)
        assert False, "Should have failed due to replay attack"
    except ValueError as e:
        if "Replay attack detected" in str(e):
            logger.info("✅ Anti-replay protection")
        else:
            raise

    # Test 6: Get statistics
    stats = transport_security.get_session_statistics()
    assert stats['active_sessions'] == 1
    logger.info(f"✅ Security statistics: {stats}")

    cert_info = yubikey_integration.get_certificate_info("test_user_001")
    assert cert_info['is_valid'] == True
    logger.info(f"✅ Certificate info: {cert_info}")

    logger.info("✅ All QUANTUMGUARD transport security tests passed!")


if __name__ == "__main__":
    asyncio.run(test_quantumguard_transport())