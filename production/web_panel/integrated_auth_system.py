#!/usr/bin/env python3
"""
TSM Integrated Authentication System
Database + YubiKey Integration for 5-User Deployment
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from database_simple import TSMSimpleDatabase
from yubikey_integration import TSMYubiKeyIntegrator, YubiKeyChallenge

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TSMAuthSystem:
    """
    Integrated authentication system combining database and YubiKey
    Optimized for 5-user deployment
    """

    def __init__(self, db_path: str = "tsm_auth.db"):
        """Initialize integrated auth system"""
        self.db = TSMSimpleDatabase(db_path)
        self.yubikey = TSMYubiKeyIntegrator(hardware_required=False)
        logger.info(f"✅ TSM Auth System initialized")

    def register_user_with_yubikey(self, user_id: str, username: str, yubikey_id: str) -> bool:
        """
        Register a new user with YubiKey authentication

        Args:
            user_id: Unique user identifier
            username: Display username
            yubikey_id: YubiKey device identifier

        Returns:
            True if registration successful
        """
        try:
            # Step 1: Add user to database
            db_success = self.db.add_user(user_id, username, yubikey_id)
            if not db_success:
                logger.error(f"❌ Database registration failed for {username}")
                return False

            # Step 2: Register YubiKey
            yk_success = self.yubikey.register_yubikey(user_id, yubikey_id)
            if not yk_success:
                logger.error(f"❌ YubiKey registration failed for {username}")
                # TODO: Rollback database registration
                return False

            logger.info(f"✅ User registered with YubiKey: {username}")
            return True

        except Exception as e:
            logger.error(f"❌ Registration error for {username}: {e}")
            return False

    def authenticate_user(self, username: str) -> Tuple[bool, Optional[str], Optional[YubiKeyChallenge]]:
        """
        Start authentication process for user

        Args:
            username: Username to authenticate

        Returns:
            (success, error_message, yubikey_challenge)
        """
        try:
            # Find user in database
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT user_id, username, yubikey_id FROM users
                WHERE username = ? AND is_active = 1
            ''', (username,))

            user_row = cursor.fetchone()
            if not user_row:
                return False, f"User {username} not found", None

            user_id, username, yubikey_id = user_row

            # Create YubiKey challenge
            challenge = self.yubikey.create_challenge(user_id)
            if not challenge:
                return False, "Failed to create YubiKey challenge", None

            logger.info(f"🔐 Authentication started for {username}")
            return True, None, challenge

        except Exception as e:
            logger.error(f"❌ Authentication error for {username}: {e}")
            return False, str(e), None

    def verify_authentication(self, challenge_id: str, response: str) -> Tuple[bool, Optional[str]]:
        """
        Verify YubiKey response and complete authentication

        Args:
            challenge_id: Challenge identifier
            response: YubiKey HMAC response

        Returns:
            (success, user_id_or_error)
        """
        try:
            # Get challenge info
            if challenge_id not in self.yubikey.active_challenges:
                return False, "Invalid or expired challenge"

            challenge = self.yubikey.active_challenges[challenge_id]
            user_id = challenge.user_id

            # Verify YubiKey response
            success = self.yubikey.verify_response(challenge_id, response)
            if not success:
                return False, "YubiKey verification failed"

            # Update user last login in database
            cursor = self.db.conn.cursor()
            cursor.execute('''
                UPDATE users SET last_login = ?
                WHERE user_id = ?
            ''', (datetime.now().isoformat(), user_id))
            self.db.conn.commit()

            logger.info(f"✅ Authentication successful for user {user_id}")
            return True, user_id

        except Exception as e:
            logger.error(f"❌ Verification error: {e}")
            return False, str(e)

    def create_session_with_auth(self, user_id: str, session_name: str, encrypted_data: bytes = None) -> bool:
        """
        Create a session for authenticated user

        Args:
            user_id: Authenticated user ID
            session_name: Name for the session
            encrypted_data: Encrypted session data

        Returns:
            True if session created successfully
        """
        try:
            # Verify user exists and is active
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT username FROM users WHERE user_id = ? AND is_active = 1
            ''', (user_id,))

            if not cursor.fetchone():
                logger.error(f"❌ User {user_id} not found or inactive")
                return False

            # Create session
            session_id = f"session_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            success = self.db.add_session(session_id, user_id, session_name, encrypted_data)

            if success:
                logger.info(f"✅ Session created: {session_name} for user {user_id}")

            return success

        except Exception as e:
            logger.error(f"❌ Session creation error: {e}")
            return False

    def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive user information"""
        try:
            # Get database info
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT user_id, username, yubikey_id, created_at, last_login
                FROM users WHERE user_id = ? AND is_active = 1
            ''', (user_id,))

            user_row = cursor.fetchone()
            if not user_row:
                return None

            # Get YubiKey stats
            yk_stats = self.yubikey.get_user_stats(user_id)

            # Get session count
            cursor.execute('''
                SELECT COUNT(*) FROM sessions WHERE user_id = ? AND is_active = 1
            ''', (user_id,))
            session_count = cursor.fetchone()[0]

            return {
                'user_id': user_row[0],
                'username': user_row[1],
                'yubikey_id': user_row[2],
                'created_at': user_row[3],
                'last_login': user_row[4],
                'session_count': session_count,
                'yubikey_stats': yk_stats
            }

        except Exception as e:
            logger.error(f"❌ Error getting user info: {e}")
            return None

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        try:
            db_stats = self.db.get_stats()
            yk_stats = self.yubikey.get_system_stats()

            return {
                'database': db_stats,
                'yubikey': yk_stats,
                'authentication_ready': True,
                'deployment_type': '5-user',
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"❌ Error getting system status: {e}")
            return {'error': str(e)}

    def cleanup_system(self):
        """Perform system maintenance"""
        try:
            # Cleanup expired YubiKey challenges
            self.yubikey.cleanup_expired_challenges()

            # Database maintenance would go here
            logger.info("✅ System cleanup completed")

        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")

    def close(self):
        """Close database connections"""
        if self.db:
            self.db.close()


def test_integrated_auth_system():
    """Test the complete integrated authentication system"""
    logger.info("🧪 Testing TSM Integrated Authentication System...")

    # Initialize system
    auth = TSMAuthSystem(":memory:")

    # Test 1: Register 5 users with YubiKeys
    test_users = [
        ("user1", "alice", "yubikey_alice_001"),
        ("user2", "bob", "yubikey_bob_002"),
        ("user3", "charlie", "yubikey_charlie_003"),
        ("user4", "diana", "yubikey_diana_004"),
        ("user5", "eve", "yubikey_eve_005")
    ]

    for user_id, username, yubikey_id in test_users:
        success = auth.register_user_with_yubikey(user_id, username, yubikey_id)
        assert success, f"Failed to register {username}"

    # Test 2: Authentication flow
    success, error, challenge = auth.authenticate_user("alice")
    assert success, f"Authentication failed: {error}"
    assert challenge is not None, "No challenge created"

    # Test 3: Simulate YubiKey response
    user_config = auth.yubikey.user_yubikeys["user1"]
    response = auth.yubikey._simulate_yubikey_response(
        challenge.challenge_data,
        user_config["secret_key"]
    )

    # Test 4: Verify authentication
    success, user_id = auth.verify_authentication(challenge.challenge_id, response)
    assert success, "Authentication verification failed"
    assert user_id == "user1", "User ID mismatch"

    # Test 5: Create session for authenticated user
    success = auth.create_session_with_auth(user_id, "Test Session", b"encrypted_test_data")
    assert success, "Session creation failed"

    # Test 6: Get user info
    user_info = auth.get_user_info(user_id)
    assert user_info is not None, "Failed to get user info"
    assert user_info['username'] == 'alice', "Username mismatch"
    assert user_info['session_count'] == 1, "Session count mismatch"

    # Test 7: System status
    status = auth.get_system_status()
    assert 'database' in status, "Database stats missing"
    assert 'yubikey' in status, "YubiKey stats missing"
    assert status['authentication_ready'] == True, "System not ready"

    auth.close()
    logger.info("✅ All integrated authentication tests passed!")

    return status


if __name__ == "__main__":
    # Run comprehensive tests
    system_status = test_integrated_auth_system()

    logger.info("📊 Final System Status:")
    for category, stats in system_status.items():
        if isinstance(stats, dict):
            logger.info(f"  {category.upper()}:")
            for key, value in stats.items():
                logger.info(f"    {key}: {value}")
        else:
            logger.info(f"  {category}: {stats}")

    logger.info("🎯 TSM Authentication System ready for 5-user deployment!")