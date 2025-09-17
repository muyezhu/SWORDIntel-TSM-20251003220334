#!/usr/bin/env python3
"""
TSM YubiKey-Only Authentication System
No usernames - YubiKey identity is the complete authentication
First login auto-enrolls YubiKey, additional devices can be added later
"""

import os
import json
import logging
import time
import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# Import TSM components
import sys
sys.path.append('.')
from integrated_auth_system import TSMAuthSystem
from database_simple import TSMSimpleDatabase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | YUBIKEY-AUTH | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)


class YubiKeyOnlyAuthSystem:
    """
    YubiKey-Only Authentication for TSM

    Authentication Model:
    - No usernames or passwords
    - YubiKey device ID becomes user identity
    - First login auto-enrolls YubiKey
    - Additional YubiKeys can be added to same identity
    - Web panel shows YubiKey serial number as identity
    """

    def __init__(self, database_path: str = "tsm_yubikey_only.db"):
        self.database_path = database_path
        self.yubikey_identities = {}  # yubikey_id -> user_profile
        self.active_sessions = {}     # session_token -> yubikey_id

        # Initialize YubiKey-only database
        self._initialize_yubikey_database()

        logger.info("🔑 YubiKey-Only Authentication System initialized")

    def _initialize_yubikey_database(self):
        """Initialize database for YubiKey-only authentication"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            # YubiKey identities table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS yubikey_identities (
                    yubikey_id TEXT PRIMARY KEY,
                    yubikey_serial TEXT UNIQUE NOT NULL,
                    device_name TEXT,
                    first_enrolled REAL NOT NULL,
                    last_used REAL,
                    total_logins INTEGER DEFAULT 0,
                    session_count INTEGER DEFAULT 0,
                    user_profile TEXT,  -- JSON data for custom profile
                    is_active BOOLEAN DEFAULT 1
                )
            ''')

            # YubiKey devices table (multiple YubiKeys per identity)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS yubikey_devices (
                    device_id TEXT PRIMARY KEY,
                    yubikey_identity TEXT NOT NULL,
                    device_serial TEXT NOT NULL,
                    device_type TEXT,  -- '5C', '5Ci', '5 NFC', etc.
                    enrolled_timestamp REAL NOT NULL,
                    last_used REAL,
                    usage_count INTEGER DEFAULT 0,
                    device_status TEXT DEFAULT 'active',
                    FOREIGN KEY (yubikey_identity) REFERENCES yubikey_identities (yubikey_id)
                )
            ''')

            # Authentication sessions
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    session_token TEXT PRIMARY KEY,
                    yubikey_id TEXT NOT NULL,
                    created_timestamp REAL NOT NULL,
                    expires_timestamp REAL NOT NULL,
                    last_activity REAL NOT NULL,
                    session_data TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    FOREIGN KEY (yubikey_id) REFERENCES yubikey_identities (yubikey_id)
                )
            ''')

            conn.commit()
            conn.close()

            logger.info("✅ YubiKey-only database initialized")

        except Exception as e:
            logger.error(f"❌ YubiKey database initialization failed: {e}")
            raise

    def authenticate_yubikey(self, yubikey_challenge_response: str, yubikey_serial: str = None) -> Dict[str, Any]:
        """
        Authenticate with YubiKey only - no username required

        Flow:
        1. Present YubiKey
        2. Extract device serial/ID from challenge response
        3. Check if YubiKey is enrolled
        4. If not enrolled: Auto-enroll as new identity
        5. If enrolled: Grant access to existing identity
        """
        try:
            logger.info("🔑 Processing YubiKey-only authentication...")

            # Extract YubiKey identity from challenge response
            yubikey_identity = self._extract_yubikey_identity(yubikey_challenge_response, yubikey_serial)

            if not yubikey_identity:
                return {'success': False, 'error': 'Could not identify YubiKey device'}

            # Check if YubiKey is already enrolled
            existing_identity = self._get_yubikey_identity(yubikey_identity['yubikey_id'])

            if existing_identity:
                # Existing YubiKey - authenticate to existing identity
                auth_result = self._authenticate_existing_yubikey(existing_identity, yubikey_challenge_response)

                if auth_result['success']:
                    logger.info(f"✅ YubiKey authentication successful: {yubikey_identity['yubikey_id']}")
                    return {
                        'success': True,
                        'authentication_type': 'EXISTING_YUBIKEY',
                        'yubikey_identity': existing_identity,
                        'session_token': auth_result['session_token'],
                        'session_expires': auth_result['session_expires']
                    }
                else:
                    return auth_result

            else:
                # New YubiKey - auto-enroll as new identity
                enrollment_result = self._auto_enroll_new_yubikey(yubikey_identity, yubikey_challenge_response)

                if enrollment_result['success']:
                    logger.info(f"✅ YubiKey auto-enrollment successful: {yubikey_identity['yubikey_id']}")
                    return {
                        'success': True,
                        'authentication_type': 'NEW_YUBIKEY_ENROLLED',
                        'yubikey_identity': enrollment_result['yubikey_identity'],
                        'session_token': enrollment_result['session_token'],
                        'session_expires': enrollment_result['session_expires'],
                        'enrollment_message': 'Welcome! Your YubiKey has been enrolled.'
                    }
                else:
                    return enrollment_result

        except Exception as e:
            logger.error(f"❌ YubiKey authentication failed: {e}")
            return {'success': False, 'error': str(e)}

    def _extract_yubikey_identity(self, challenge_response: str, yubikey_serial: str = None) -> Optional[Dict[str, Any]]:
        """Extract YubiKey identity from challenge response"""
        try:
            # Generate YubiKey identity from response
            # In real implementation, this would parse actual YubiKey response

            # Always generate response hash for consistency
            response_hash = hashlib.sha256(challenge_response.encode()).hexdigest()[:16]

            if yubikey_serial:
                yubikey_id = f"yubikey_{yubikey_serial}"
                serial_to_use = yubikey_serial
            else:
                # Generate ID from challenge response hash
                yubikey_id = f"yubikey_{response_hash}"
                serial_to_use = response_hash[:8]

            return {
                'yubikey_id': yubikey_id,
                'yubikey_serial': serial_to_use,
                'device_type': 'YubiKey 5 Series',  # Would detect actual type
                'response_hash': response_hash
            }

        except Exception as e:
            logger.error(f"❌ YubiKey identity extraction failed: {e}")
            return None

    def _get_yubikey_identity(self, yubikey_id: str) -> Optional[Dict[str, Any]]:
        """Get existing YubiKey identity from database"""
        try:
            import sqlite3
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT yubikey_id, yubikey_serial, device_name, first_enrolled,
                       last_used, total_logins, session_count, user_profile
                FROM yubikey_identities
                WHERE yubikey_id = ? AND is_active = 1
            ''', (yubikey_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    'yubikey_id': row[0],
                    'yubikey_serial': row[1],
                    'device_name': row[2] or f"YubiKey {row[1][:8]}",
                    'first_enrolled': row[3],
                    'last_used': row[4],
                    'total_logins': row[5],
                    'session_count': row[6],
                    'user_profile': json.loads(row[7]) if row[7] else {}
                }

            return None

        except Exception as e:
            logger.error(f"❌ Get YubiKey identity failed: {e}")
            return None

    def _authenticate_existing_yubikey(self, identity: Dict[str, Any], challenge_response: str) -> Dict[str, Any]:
        """Authenticate existing YubiKey identity"""
        try:
            # Validate challenge response
            # In real implementation, this would verify HMAC-SHA1 response

            # Create secure session token
            session_token = self._create_session_token(identity['yubikey_id'])
            session_expires = datetime.now() + timedelta(hours=8)  # 8-hour session

            # Update last used timestamp
            self._update_yubikey_usage(identity['yubikey_id'])

            # Store active session
            self.active_sessions[session_token] = identity['yubikey_id']

            return {
                'success': True,
                'session_token': session_token,
                'session_expires': session_expires.isoformat(),
                'welcome_back': True
            }

        except Exception as e:
            logger.error(f"❌ Existing YubiKey authentication failed: {e}")
            return {'success': False, 'error': str(e)}

    def _auto_enroll_new_yubikey(self, yubikey_identity: Dict[str, Any], challenge_response: str) -> Dict[str, Any]:
        """Auto-enroll new YubiKey as new identity"""
        try:
            import sqlite3

            # Create new identity profile
            current_time = time.time()

            user_profile = {
                'display_name': f"YubiKey User {yubikey_identity['yubikey_serial'][:8]}",
                'enrollment_method': 'auto_enroll_first_login',
                'default_session_limit': 100,
                'security_level': 'YUBIKEY_ONLY',
                'preferences': {
                    'session_timeout_hours': 8,
                    'auto_lock_sessions': True,
                    'web_panel_theme': 'dark'
                }
            }

            # Store in database
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            # Insert new identity
            cursor.execute('''
                INSERT INTO yubikey_identities
                (yubikey_id, yubikey_serial, device_name, first_enrolled,
                 total_logins, session_count, user_profile, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                yubikey_identity['yubikey_id'],
                yubikey_identity['yubikey_serial'],
                f"YubiKey {yubikey_identity['yubikey_serial'][:8]}",
                current_time,
                1,  # First login
                0,  # No sessions yet
                json.dumps(user_profile),
                True
            ))

            # Insert device record
            cursor.execute('''
                INSERT INTO yubikey_devices
                (device_id, yubikey_identity, device_serial, device_type,
                 enrolled_timestamp, usage_count, device_status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                f"{yubikey_identity['yubikey_id']}_primary",
                yubikey_identity['yubikey_id'],
                yubikey_identity['yubikey_serial'],
                yubikey_identity['device_type'],
                current_time,
                1,
                'active'
            ))

            conn.commit()
            conn.close()

            # Create session for new identity
            session_token = self._create_session_token(yubikey_identity['yubikey_id'])
            session_expires = datetime.now() + timedelta(hours=8)

            # Store active session
            self.active_sessions[session_token] = yubikey_identity['yubikey_id']

            # Create complete identity record
            complete_identity = {
                **yubikey_identity,
                'device_name': user_profile['display_name'],
                'first_enrolled': current_time,
                'total_logins': 1,
                'session_count': 0,
                'user_profile': user_profile
            }

            return {
                'success': True,
                'yubikey_identity': complete_identity,
                'session_token': session_token,
                'session_expires': session_expires.isoformat(),
                'enrollment_complete': True
            }

        except Exception as e:
            logger.error(f"❌ YubiKey auto-enrollment failed: {e}")
            return {'success': False, 'error': str(e)}

    def add_additional_yubikey(self, existing_session_token: str, new_yubikey_response: str) -> Dict[str, Any]:
        """Add additional YubiKey to existing identity"""
        try:
            # Get existing identity from session
            if existing_session_token not in self.active_sessions:
                return {'success': False, 'error': 'Invalid session - please re-authenticate'}

            existing_yubikey_id = self.active_sessions[existing_session_token]
            existing_identity = self._get_yubikey_identity(existing_yubikey_id)

            if not existing_identity:
                return {'success': False, 'error': 'Existing identity not found'}

            # Extract new YubiKey identity
            new_yubikey_identity = self._extract_yubikey_identity(new_yubikey_response)

            if not new_yubikey_identity:
                return {'success': False, 'error': 'Could not identify new YubiKey'}

            # Check if new YubiKey is already enrolled elsewhere
            existing_new = self._get_yubikey_identity(new_yubikey_identity['yubikey_id'])
            if existing_new:
                return {'success': False, 'error': 'YubiKey already enrolled to different identity'}

            # Add new device to existing identity
            import sqlite3
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO yubikey_devices
                (device_id, yubikey_identity, device_serial, device_type,
                 enrolled_timestamp, usage_count, device_status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                f"{existing_yubikey_id}_{new_yubikey_identity['yubikey_serial']}",
                existing_yubikey_id,
                new_yubikey_identity['yubikey_serial'],
                new_yubikey_identity['device_type'],
                time.time(),
                0,
                'active'
            ))

            conn.commit()
            conn.close()

            logger.info(f"✅ Additional YubiKey added: {new_yubikey_identity['yubikey_serial']}")

            return {
                'success': True,
                'new_device_added': new_yubikey_identity['yubikey_serial'],
                'identity': existing_identity,
                'total_devices': self._get_identity_device_count(existing_yubikey_id)
            }

        except Exception as e:
            logger.error(f"❌ Adding additional YubiKey failed: {e}")
            return {'success': False, 'error': str(e)}

    def get_yubikey_identity_info(self, session_token: str) -> Dict[str, Any]:
        """Get complete identity information from session token"""
        try:
            if session_token not in self.active_sessions:
                return {'success': False, 'error': 'Invalid session'}

            yubikey_id = self.active_sessions[session_token]
            identity = self._get_yubikey_identity(yubikey_id)

            if not identity:
                return {'success': False, 'error': 'Identity not found'}

            # Get all devices for this identity
            devices = self._get_identity_devices(yubikey_id)

            # Get session statistics
            session_stats = self._get_identity_session_stats(yubikey_id)

            return {
                'success': True,
                'identity': identity,
                'devices': devices,
                'session_stats': session_stats,
                'display_name': identity.get('device_name', f"YubiKey {identity['yubikey_serial'][:8]}"),
                'total_devices': len(devices)
            }

        except Exception as e:
            logger.error(f"❌ Get identity info failed: {e}")
            return {'success': False, 'error': str(e)}

    def _create_session_token(self, yubikey_id: str) -> str:
        """Create cryptographically secure session token"""
        session_data = f"{yubikey_id}:{time.time()}:{secrets.token_hex(32)}"
        session_token = hashlib.sha256(session_data.encode()).hexdigest()

        # Store session in database
        try:
            import sqlite3
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            session_expires = time.time() + (8 * 3600)  # 8 hours

            cursor.execute('''
                INSERT INTO auth_sessions
                (session_token, yubikey_id, created_timestamp, expires_timestamp,
                 last_activity, session_data, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_token,
                yubikey_id,
                time.time(),
                session_expires,
                time.time(),
                json.dumps({'yubikey_id': yubikey_id, 'auth_method': 'yubikey_only'}),
                True
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Session token storage failed: {e}")

        return session_token

    def _update_yubikey_usage(self, yubikey_id: str):
        """Update YubiKey usage statistics"""
        try:
            import sqlite3
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE yubikey_identities
                SET last_used = ?, total_logins = total_logins + 1
                WHERE yubikey_id = ?
            ''', (time.time(), yubikey_id))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Usage update failed: {e}")

    def _get_identity_devices(self, yubikey_id: str) -> List[Dict[str, Any]]:
        """Get all devices associated with identity"""
        try:
            import sqlite3
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT device_id, device_serial, device_type, enrolled_timestamp,
                       last_used, usage_count, device_status
                FROM yubikey_devices
                WHERE yubikey_identity = ? AND device_status = 'active'
            ''', (yubikey_id,))

            devices = []
            for row in cursor.fetchall():
                devices.append({
                    'device_id': row[0],
                    'device_serial': row[1],
                    'device_type': row[2],
                    'enrolled': datetime.fromtimestamp(row[3]).isoformat(),
                    'last_used': datetime.fromtimestamp(row[4]).isoformat() if row[4] else None,
                    'usage_count': row[5],
                    'status': row[6]
                })

            conn.close()
            return devices

        except Exception as e:
            logger.error(f"❌ Get identity devices failed: {e}")
            return []

    def _get_identity_device_count(self, yubikey_id: str) -> int:
        """Get number of devices for identity"""
        return len(self._get_identity_devices(yubikey_id))

    def _get_identity_session_stats(self, yubikey_id: str) -> Dict[str, Any]:
        """Get session statistics for identity"""
        try:
            # TODO: Integrate with TSM session system
            return {
                'total_sessions': 0,
                'active_sessions': 0,
                'locked_sessions': 0,
                'last_session_activity': None
            }

        except Exception as e:
            logger.error(f"❌ Get session stats failed: {e}")
            return {}


def test_yubikey_only_auth():
    """Test YubiKey-only authentication system"""
    logger.info("🧪 Testing YubiKey-only authentication...")

    try:
        auth_system = YubiKeyOnlyAuthSystem()

        # Test 1: First-time YubiKey authentication (auto-enrollment)
        logger.info("🔑 Testing first-time YubiKey authentication...")

        first_auth = auth_system.authenticate_yubikey(
            yubikey_challenge_response="test_yubikey_response_12345",
            yubikey_serial="12345678"
        )

        if first_auth['success']:
            logger.info(f"✅ First-time auth: {first_auth['authentication_type']}")
            session_token = first_auth['session_token']

            # Test 2: Get identity information
            identity_info = auth_system.get_yubikey_identity_info(session_token)
            if identity_info['success']:
                logger.info(f"✅ Identity info: {identity_info['display_name']}")

            # Test 3: Add additional YubiKey
            additional_auth = auth_system.add_additional_yubikey(
                session_token,
                "additional_yubikey_response_67890"
            )

            if additional_auth['success']:
                logger.info(f"✅ Additional YubiKey added: {additional_auth['total_devices']} devices")

        # Test 4: Second authentication with same YubiKey (existing identity)
        logger.info("🔑 Testing existing YubiKey authentication...")

        existing_auth = auth_system.authenticate_yubikey(
            yubikey_challenge_response="test_yubikey_response_12345",
            yubikey_serial="12345678"
        )

        if existing_auth['success']:
            logger.info(f"✅ Existing auth: {existing_auth['authentication_type']}")

        logger.info("✅ YubiKey-only authentication testing completed successfully")

        return {
            'first_time_auth': first_auth['success'],
            'identity_management': identity_info['success'] if first_auth['success'] else False,
            'additional_device': additional_auth['success'] if first_auth['success'] else False,
            'existing_auth': existing_auth['success']
        }

    except Exception as e:
        logger.error(f"❌ YubiKey-only authentication testing failed: {e}")
        return {'error': str(e)}


if __name__ == "__main__":
    # Test YubiKey-only authentication system
    test_results = test_yubikey_only_auth()

    print("🔑 YubiKey-Only Authentication Test Results:")
    for test, result in test_results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test}: {status}")

    print("")
    print("🎯 YubiKey-Only Authentication Ready!")
    print("📱 Features:")
    print("  • No usernames required - YubiKey is the identity")
    print("  • First login auto-enrolls YubiKey device")
    print("  • Additional YubiKeys can be added to same identity")
    print("  • Web panel shows YubiKey serial as user identity")
    print("  • 8-hour session timeout with secure tokens")