#!/usr/bin/env python3
"""
TSM Database - Simple 5-User Implementation
Phase 1 Foundation - Working SQLite for 5 users
"""

import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TSMSimpleDatabase:
    """Simple SQLite database for 5-user TSM deployment"""

    def __init__(self, db_path: str = "tsm_simple.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute('PRAGMA foreign_keys = ON')
        self._init_tables()
        logger.info(f"✅ TSM Simple Database ready: {db_path}")

    def _init_tables(self):
        """Initialize database tables"""
        cursor = self.conn.cursor()

        # Users table - maximum 5 users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                yubikey_id TEXT,
                created_at TEXT NOT NULL,
                last_login TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')

        # Sessions table - up to 20 sessions per user
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                session_name TEXT NOT NULL,
                encrypted_data BLOB,
                created_at TEXT NOT NULL,
                last_accessed TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        # Settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        ''')

        # Initialize settings for 5-user deployment
        settings = [
            ('max_users', '5'),
            ('max_sessions_per_user', '20'),
            ('deployment_type', '5-user'),
            ('post_quantum_crypto', '1')
        ]

        for key, value in settings:
            cursor.execute('''
                INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
            ''', (key, value))

        # Create indices for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_active ON sessions(is_active)')

        self.conn.commit()

    def add_user(self, user_id: str, username: str, yubikey_id: Optional[str] = None) -> bool:
        """Add a user (max 5)"""
        try:
            cursor = self.conn.cursor()

            # Check user limit
            cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
            count = cursor.fetchone()[0]

            if count >= 5:
                logger.error(f"❌ User limit reached (5/5)")
                return False

            cursor.execute('''
                INSERT INTO users (user_id, username, yubikey_id, created_at)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, yubikey_id, datetime.now().isoformat()))

            self.conn.commit()
            logger.info(f"✅ User added: {username} ({count + 1}/5)")
            return True

        except sqlite3.IntegrityError:
            logger.error(f"❌ User {username} already exists")
            return False

    def add_session(self, session_id: str, user_id: str, session_name: str, encrypted_data: bytes = None) -> bool:
        """Add a session for a user"""
        try:
            cursor = self.conn.cursor()

            # Check session limit for user
            cursor.execute('''
                SELECT COUNT(*) FROM sessions WHERE user_id = ? AND is_active = 1
            ''', (user_id,))
            count = cursor.fetchone()[0]

            if count >= 20:
                logger.warning(f"⚠️ Session limit reached for user {user_id}, removing oldest")
                # Remove oldest session
                cursor.execute('''
                    DELETE FROM sessions WHERE session_id = (
                        SELECT session_id FROM sessions
                        WHERE user_id = ? AND is_active = 1
                        ORDER BY last_accessed ASC LIMIT 1
                    )
                ''', (user_id,))

            now = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO sessions
                (session_id, user_id, session_name, encrypted_data, created_at, last_accessed)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, user_id, session_name, encrypted_data, now, now))

            self.conn.commit()
            logger.info(f"✅ Session added: {session_name}")
            return True

        except Exception as e:
            logger.error(f"❌ Cannot add session: {e}")
            return False

    def get_user_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all active sessions for a user"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT session_id, session_name, created_at, last_accessed
            FROM sessions
            WHERE user_id = ? AND is_active = 1
            ORDER BY last_accessed DESC
        ''', (user_id,))

        return [
            {
                'session_id': row[0],
                'session_name': row[1],
                'created_at': row[2],
                'last_accessed': row[3]
            }
            for row in cursor.fetchall()
        ]

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        cursor = self.conn.cursor()

        # User count
        cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
        user_count = cursor.fetchone()[0]

        # Session count
        cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
        session_count = cursor.fetchone()[0]

        # Sessions per user
        cursor.execute('''
            SELECT u.username, COUNT(s.session_id) as session_count
            FROM users u
            LEFT JOIN sessions s ON u.user_id = s.user_id AND s.is_active = 1
            WHERE u.is_active = 1
            GROUP BY u.user_id, u.username
        ''')
        sessions_per_user = dict(cursor.fetchall())

        return {
            'users': user_count,
            'sessions': session_count,
            'max_users': 5,
            'max_sessions_per_user': 20,
            'sessions_per_user': sessions_per_user,
            'database_path': self.db_path
        }

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


def test_simple_database():
    """Test the simple 5-user database"""
    logger.info("🧪 Testing TSM Simple Database...")

    db = TSMSimpleDatabase(":memory:")

    # Test adding 5 users
    for i in range(1, 6):
        success = db.add_user(f"user{i}", f"testuser{i}", f"yubikey{i}")
        assert success, f"Failed to add user {i}"

    # Test 6th user fails
    success = db.add_user("user6", "testuser6")
    assert not success, "Should reject 6th user"

    # Test adding sessions
    for user_num in range(1, 4):  # First 3 users
        for session_num in range(1, 6):  # 5 sessions each
            success = db.add_session(
                f"session_{user_num}_{session_num}",
                f"user{user_num}",
                f"Test Session {session_num}",
                b"encrypted_data"
            )
            assert success, f"Failed to add session {session_num} for user{user_num}"

    # Test getting sessions
    sessions = db.get_user_sessions("user1")
    assert len(sessions) == 5, f"Expected 5 sessions, got {len(sessions)}"

    # Test statistics
    stats = db.get_stats()
    logger.info(f"📊 Database stats: {stats}")

    assert stats['users'] == 5, "Should have 5 users"
    assert stats['sessions'] == 15, "Should have 15 sessions"

    db.close()
    logger.info("✅ All simple database tests passed!")


if __name__ == "__main__":
    test_simple_database()

    # Create a real database file for Phase 1
    logger.info("🚀 Creating Phase 1 production database...")
    prod_db = TSMSimpleDatabase("tsm_phase1.db")

    # Add initial admin user
    prod_db.add_user("admin", "admin", "yubikey_admin_001")

    stats = prod_db.get_stats()
    logger.info(f"📊 Production database ready: {stats}")

    prod_db.close()
    logger.info("✅ Phase 1 database setup complete!")