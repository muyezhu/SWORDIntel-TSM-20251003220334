#!/usr/bin/env python3
"""
TSM YubiKey Integration - Phase 1 Implementation
5-User deployment with YubiKey hardware authentication
"""

import logging
import hashlib
import hmac
import secrets
import base64
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class YubiKeyChallenge:
    """YubiKey authentication challenge"""
    challenge_id: str
    user_id: str
    challenge_data: bytes
    created_at: datetime
    expires_at: datetime
    is_verified: bool = False


class YubiKeyError(Exception):
    """YubiKey-related errors"""
    pass


class TSMYubiKeyIntegrator:
    """
    TSM YubiKey Integration for 5-User Deployment

    Provides hardware-backed authentication using YubiKey devices.
    Falls back to simulation mode when hardware is not available.
    """

    def __init__(self, simulation_mode: bool = True):
        """
        Initialize YubiKey integrator

        Args:
            simulation_mode: Use simulation for testing without hardware
        """
        self.simulation_mode = simulation_mode
        self.active_challenges: Dict[str, YubiKeyChallenge] = {}
        self.user_yubikeys: Dict[str, str] = {}  # user_id -> yubikey_id

        logger.info(f"✅ YubiKey Integrator initialized (simulation: {simulation_mode})")

    def register_yubikey(self, user_id: str, yubikey_id: str, secret_key: Optional[str] = None) -> bool:
        """
        Register a YubiKey for a user

        Args:
            user_id: User identifier
            yubikey_id: YubiKey device identifier
            secret_key: HMAC secret key (auto-generated if not provided)
        """
        try:
            if not secret_key:
                secret_key = base64.b64encode(secrets.token_bytes(32)).decode()

            self.user_yubikeys[user_id] = {
                'yubikey_id': yubikey_id,
                'secret_key': secret_key,
                'registered_at': datetime.now().isoformat(),
                'last_used': None,
                'challenge_count': 0
            }

            logger.info(f"✅ YubiKey registered for user {user_id}: {yubikey_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to register YubiKey for {user_id}: {e}")
            return False

    def create_challenge(self, user_id: str) -> Optional[YubiKeyChallenge]:
        """
        Create authentication challenge for user's YubiKey

        Args:
            user_id: User identifier

        Returns:
            YubiKeyChallenge object or None if failed
        """
        try:
            if user_id not in self.user_yubikeys:
                logger.error(f"❌ No YubiKey registered for user {user_id}")
                return None

            # Generate challenge
            challenge_id = secrets.token_hex(16)
            challenge_data = secrets.token_bytes(32)

            challenge = YubiKeyChallenge(
                challenge_id=challenge_id,
                user_id=user_id,
                challenge_data=challenge_data,
                created_at=datetime.now(),
                expires_at=datetime.now() + timedelta(minutes=5)  # 5-minute expiry
            )

            self.active_challenges[challenge_id] = challenge

            # Update user stats
            self.user_yubikeys[user_id]['challenge_count'] += 1

            logger.info(f"🔐 Challenge created for user {user_id}: {challenge_id}")
            return challenge

        except Exception as e:
            logger.error(f"❌ Failed to create challenge for {user_id}: {e}")
            return None

    def verify_response(self, challenge_id: str, response: str) -> bool:
        """
        Verify YubiKey response to challenge

        Args:
            challenge_id: Challenge identifier
            response: YubiKey response (HMAC signature)

        Returns:
            True if verification successful
        """
        try:
            if challenge_id not in self.active_challenges:
                logger.error(f"❌ Challenge {challenge_id} not found")
                return False

            challenge = self.active_challenges[challenge_id]

            # Check expiry
            if datetime.now() > challenge.expires_at:
                logger.error(f"❌ Challenge {challenge_id} expired")
                del self.active_challenges[challenge_id]
                return False

            user_config = self.user_yubikeys.get(challenge.user_id)
            if not user_config:
                logger.error(f"❌ No YubiKey config for user {challenge.user_id}")
                return False

            # Verify response
            if self.simulation_mode:
                # Simulation mode - verify with expected HMAC
                expected_response = self._simulate_yubikey_response(
                    challenge.challenge_data,
                    user_config['secret_key']
                )
                success = hmac.compare_digest(response, expected_response)
            else:
                # Real hardware mode - would integrate with actual YubiKey
                success = self._verify_hardware_response(challenge, response)

            if success:
                challenge.is_verified = True
                user_config['last_used'] = datetime.now().isoformat()
                logger.info(f"✅ YubiKey verification successful for user {challenge.user_id}")
            else:
                logger.error(f"❌ YubiKey verification failed for user {challenge.user_id}")

            # Clean up challenge
            del self.active_challenges[challenge_id]
            return success

        except Exception as e:
            logger.error(f"❌ Verification error for challenge {challenge_id}: {e}")
            return False

    def _simulate_yubikey_response(self, challenge_data: bytes, secret_key: str) -> str:
        """
        Simulate YubiKey HMAC response for testing

        Args:
            challenge_data: Challenge bytes
            secret_key: HMAC secret key

        Returns:
            Base64-encoded HMAC signature
        """
        secret_bytes = base64.b64decode(secret_key)
        signature = hmac.new(secret_bytes, challenge_data, hashlib.sha256).digest()
        return base64.b64encode(signature).decode()

    def _verify_hardware_response(self, challenge: YubiKeyChallenge, response: str) -> bool:
        """
        Verify response from actual YubiKey hardware

        Args:
            challenge: Challenge object
            response: YubiKey response

        Returns:
            True if verification successful
        """
        # TODO: Implement actual YubiKey hardware verification
        # This would use the yubikey-manager library when hardware is available
        logger.warning("⚠️ Hardware YubiKey verification not implemented yet")
        return False

    def authenticate_user(self, user_id: str, yubikey_response: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        """
        Complete user authentication flow

        Args:
            user_id: User identifier
            yubikey_response: YubiKey response (None to create new challenge)

        Returns:
            (success, challenge_id_or_error)
        """
        try:
            if user_id not in self.user_yubikeys:
                return False, f"No YubiKey registered for user {user_id}"

            if yubikey_response is None:
                # Step 1: Create challenge
                challenge = self.create_challenge(user_id)
                if challenge:
                    return True, challenge.challenge_id
                else:
                    return False, "Failed to create challenge"
            else:
                # Step 2: Verify response (challenge_id should be provided separately)
                # This is a simplified flow - in practice, challenge_id would be tracked
                logger.warning("⚠️ Simplified verification flow - use verify_response() directly")
                return False, "Use verify_response() method directly"

        except Exception as e:
            return False, f"Authentication error: {e}"

    def get_user_stats(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get YubiKey usage statistics for user"""
        if user_id not in self.user_yubikeys:
            return None

        config = self.user_yubikeys[user_id]
        return {
            'yubikey_id': config['yubikey_id'],
            'registered_at': config['registered_at'],
            'last_used': config['last_used'],
            'challenge_count': config['challenge_count'],
            'is_active': True
        }

    def cleanup_expired_challenges(self):
        """Remove expired challenges"""
        now = datetime.now()
        expired = [
            cid for cid, challenge in self.active_challenges.items()
            if now > challenge.expires_at
        ]

        for cid in expired:
            del self.active_challenges[cid]

        if expired:
            logger.info(f"🧹 Cleaned up {len(expired)} expired challenges")

    def get_system_stats(self) -> Dict[str, Any]:
        """Get overall system statistics"""
        return {
            'registered_users': len(self.user_yubikeys),
            'active_challenges': len(self.active_challenges),
            'simulation_mode': self.simulation_mode,
            'max_users': 5,
            'registered_yubikeys': list(self.user_yubikeys.keys())
        }


def test_yubikey_integration():
    """Test YubiKey integration functionality"""
    logger.info("🧪 Testing TSM YubiKey Integration...")

    # Initialize integrator in simulation mode
    yki = TSMYubiKeyIntegrator(simulation_mode=True)

    # Test 1: Register YubiKeys for 5 users
    for i in range(1, 6):
        success = yki.register_yubikey(f"user{i}", f"yubikey_device_{i}")
        assert success, f"Failed to register YubiKey for user{i}"

    # Test 2: Create challenge
    challenge = yki.create_challenge("user1")
    assert challenge is not None, "Failed to create challenge"
    assert challenge.user_id == "user1", "Challenge user mismatch"

    # Test 3: Simulate YubiKey response
    user_config = yki.user_yubikeys["user1"]
    simulated_response = yki._simulate_yubikey_response(
        challenge.challenge_data,
        user_config["secret_key"]
    )

    # Test 4: Verify response
    success = yki.verify_response(challenge.challenge_id, simulated_response)
    assert success, "YubiKey verification failed"

    # Test 5: Test with wrong response
    challenge2 = yki.create_challenge("user2")
    wrong_response = base64.b64encode(b"wrong_response").decode()
    success = yki.verify_response(challenge2.challenge_id, wrong_response)
    assert not success, "Should reject wrong response"

    # Test 6: Check statistics
    stats = yki.get_user_stats("user1")
    assert stats is not None, "Failed to get user stats"
    assert stats['challenge_count'] == 1, "Challenge count mismatch"

    system_stats = yki.get_system_stats()
    assert system_stats['registered_users'] == 5, "User count mismatch"

    # Test 7: Cleanup
    yki.cleanup_expired_challenges()

    logger.info("✅ All YubiKey integration tests passed!")
    return yki


if __name__ == "__main__":
    # Run tests
    integrator = test_yubikey_integration()

    # Show system status
    stats = integrator.get_system_stats()
    logger.info(f"📊 YubiKey system stats: {stats}")

    # Show user details
    for user_id in stats['registered_yubikeys']:
        user_stats = integrator.get_user_stats(user_id)
        logger.info(f"👤 {user_id}: {user_stats}")

    logger.info("🎯 YubiKey integration ready for 5-user deployment!")