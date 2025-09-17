#!/usr/bin/env python3
"""
TSM Database - Optimized for 5-User Deployment
Simplified SQLite implementation for Phase 1 Foundation
"""

import sqlite3
import json
import os
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SessionRecord:
    """Session record for 5-user deployment"""
    session_id: str
    user_id: str
    session_name: str
    encrypted_data: bytes
    created_at: datetime
    last_accessed: datetime
    is_active: bool = True
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['last_accessed'] = self.last_accessed.isoformat()
        data['encrypted_data'] = self.encrypted_data.hex() if self.encrypted_data else None
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SessionRecord':
        """Create from dictionary"""
        data = data.copy()
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['last_accessed'] = datetime.fromisoformat(data['last_accessed'])
        if data['encrypted_data']:
            data['encrypted_data'] = bytes.fromhex(data['encrypted_data'])
        return cls(**data)


class TSMDatabase5User:
    """Optimized SQLite database for 5-user TSM deployment"""

    def __init__(self, db_path: str = "tsm_5user.db"):
        self.db_path = Path(db_path)
        self.connection_lock = threading.Lock()
        self._init_database()
        logger.info(f"✅ TSM 5-User Database initialized: {self.db_path}")

    def _init_database(self):
        """Initialize database schema optimized for 5 users"""
        # Create connection without optimizations first
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        try:
            cursor = conn.cursor()

            # Sessions table - optimized for 5 users, ~100 sessions max
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_name TEXT NOT NULL,
                    encrypted_data BLOB,
                    created_at TIMESTAMP NOT NULL,
                    last_accessed TIMESTAMP NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    metadata TEXT
                )
            ''')

            # Index for fast user lookups (5 users only)
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_sessions_user_id
                ON sessions(user_id)
            ''')

            # Index for active sessions
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_sessions_active
                ON sessions(is_active, last_accessed)
            ''')

            # Users table - simple 5-user management
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    yubikey_id TEXT UNIQUE,
                    created_at TIMESTAMP NOT NULL,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')

            # Authentication table - for YubiKey integration
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    auth_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    yubikey_challenge TEXT,
                    created_at TIMESTAMP NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    is_verified BOOLEAN DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')

            # Settings table - 5-user deployment configuration
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP NOT NULL
                )
            ''')

            # Initialize default settings for 5-user deployment
            default_settings = {
                'max_users': '5',
                'max_sessions_per_user': '20',
                'session_timeout_hours': '24',
                'auto_cleanup_enabled': '1',
                'encryption_enabled': '1',
                'yubikey_required': '1'
            }

            for key, value in default_settings.items():
                cursor.execute('''
                    INSERT OR IGNORE INTO settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                ''', (key, value, datetime.now().isoformat()))

            conn.commit()
        finally:
            conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        """Get SQLite connection with optimizations for 5-user deployment"""
        conn = sqlite3.connect(
            self.db_path,
            timeout=30,  # Sufficient for 5 users
            check_same_thread=False
        )

        # SQLite optimizations for 5-user workload
        conn.execute('PRAGMA foreign_keys = ON')
        # Skip WAL mode for in-memory databases
        if str(self.db_path) != ":memory:":
            conn.execute('PRAGMA journal_mode = WAL')  # Better for small concurrent access
        conn.execute('PRAGMA synchronous = NORMAL')  # Good balance for 5 users
        conn.execute('PRAGMA cache_size = 1000')  # Small cache, sufficient for 5 users
        conn.execute('PRAGMA temp_store = MEMORY')
        if str(self.db_path) != ":memory:":
            conn.execute('PRAGMA mmap_size = 268435456')  # 256MB mmap

        return conn

    def add_user(self, user_id: str, username: str, yubikey_id: Optional[str] = None) -> bool:
        """Add a new user (max 5 users)"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()

                    # Check user limit (5 users max)
                    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
                    user_count = cursor.fetchone()[0]

                    if user_count >= 5:
                        logger.error(f"❌ Cannot add user {username}: 5-user limit reached")
                        return False

                    cursor.execute('''
                        INSERT INTO users (user_id, username, yubikey_id, created_at, is_active)
                        VALUES (?, ?, ?, ?, 1)
                    ''', (user_id, username, yubikey_id, datetime.now().isoformat()))

                    conn.commit()
                    logger.info(f"✅ User added: {username} ({user_count + 1}/5)")
                    return True

            except sqlite3.IntegrityError as e:
                logger.error(f"❌ Cannot add user {username}: {e}")
                return False

    def add_session(self, session: SessionRecord) -> bool:
        """Add a session for a user"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()

                    # Check session limit per user (20 sessions max per user)
                    cursor.execute('''
                        SELECT COUNT(*) FROM sessions
                        WHERE user_id = ? AND is_active = 1
                    ''', (session.user_id,))

                    session_count = cursor.fetchone()[0]
                    if session_count >= 20:
                        logger.warning(f"⚠️ User {session.user_id} session limit reached (20)")
                        # Auto-cleanup oldest session
                        self._cleanup_oldest_session(session.user_id)

                    metadata_json = json.dumps(session.metadata) if session.metadata else None

                    cursor.execute('''
                        INSERT INTO sessions
                        (session_id, user_id, session_name, encrypted_data,
                         created_at, last_accessed, is_active, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        session.session_id,
                        session.user_id,
                        session.session_name,
                        session.encrypted_data,
                        session.created_at.isoformat(),
                        session.last_accessed.isoformat(),
                        session.is_active,
                        metadata_json
                    ))

                    conn.commit()
                    logger.info(f"✅ Session added: {session.session_name}")
                    return True

            except Exception as e:
                logger.error(f"❌ Cannot add session: {e}")
                return False

    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[SessionRecord]:
        """Get all sessions for a user"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()

                    query = '''
                        SELECT session_id, user_id, session_name, encrypted_data,
                               created_at, last_accessed, is_active, metadata
                        FROM sessions
                        WHERE user_id = ?
                    '''
                    params = [user_id]

                    if active_only:
                        query += ' AND is_active = 1'

                    query += ' ORDER BY last_accessed DESC'

                    cursor.execute(query, params)
                    rows = cursor.fetchall()

                    sessions = []
                    for row in rows:
                        metadata = json.loads(row[7]) if row[7] else {}
                        session = SessionRecord(
                            session_id=row[0],
                            user_id=row[1],
                            session_name=row[2],
                            encrypted_data=row[3],
                            created_at=datetime.fromisoformat(row[4]),
                            last_accessed=datetime.fromisoformat(row[5]),
                            is_active=bool(row[6]),
                            metadata=metadata
                        )
                        sessions.append(session)

                    return sessions

            except Exception as e:
                logger.error(f"❌ Cannot get sessions for user {user_id}: {e}")
                return []

    def update_session_access(self, session_id: str) -> bool:
        """Update last accessed time for a session"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        UPDATE sessions
                        SET last_accessed = ?
                        WHERE session_id = ?
                    ''', (datetime.now().isoformat(), session_id))

                    conn.commit()
                    return cursor.rowcount > 0

            except Exception as e:
                logger.error(f"❌ Cannot update session access: {e}")
                return False

    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics for 5-user deployment"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()

                    stats = {}

                    # User count
                    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
                    stats['active_users'] = cursor.fetchone()[0]

                    # Session count
                    cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
                    stats['active_sessions'] = cursor.fetchone()[0]

                    # Database size
                    stats['database_size_mb'] = self.db_path.stat().st_size / (1024 * 1024)

                    # Sessions per user
                    cursor.execute('''
                        SELECT user_id, COUNT(*) as session_count
                        FROM sessions
                        WHERE is_active = 1
                        GROUP BY user_id
                    ''')
                    stats['sessions_per_user'] = dict(cursor.fetchall())

                    # Last activity
                    cursor.execute('''
                        SELECT MAX(last_accessed) FROM sessions WHERE is_active = 1
                    ''')
                    last_activity = cursor.fetchone()[0]
                    if last_activity:
                        stats['last_activity'] = last_activity

                    return stats

            except Exception as e:
                logger.error(f"❌ Cannot get database stats: {e}")
                return {}

    def _cleanup_oldest_session(self, user_id: str):
        """Remove oldest session for user when limit reached"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE sessions
                    SET is_active = 0
                    WHERE session_id = (
                        SELECT session_id FROM sessions
                        WHERE user_id = ? AND is_active = 1
                        ORDER BY last_accessed ASC
                        LIMIT 1
                    )
                ''', (user_id,))
                conn.commit()
                logger.info(f"🧹 Cleaned up oldest session for user {user_id}")

        except Exception as e:
            logger.error(f"❌ Cannot cleanup session: {e}")

    def perform_maintenance(self):
        """Perform database maintenance for 5-user deployment"""
        with self.connection_lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()

                    # Clean up expired auth sessions
                    cursor.execute('''
                        DELETE FROM auth_sessions
                        WHERE expires_at < ?
                    ''', (datetime.now().isoformat(),))

                    # VACUUM if database is getting large (>10MB)
                    if self.db_path.stat().st_size > 10 * 1024 * 1024:
                        cursor.execute('VACUUM')
                        logger.info("🧹 Database VACUUM completed")

                    # Update statistics
                    cursor.execute('ANALYZE')

                    conn.commit()
                    logger.info("✅ Database maintenance completed")

            except Exception as e:
                logger.error(f"❌ Database maintenance failed: {e}")


def test_5user_database():
    """Test the 5-user database implementation"""
    logger.info("🧪 Testing TSM 5-User Database...")

    # Create test database
    db = TSMDatabase5User(":memory:")  # In-memory for testing

    # Test adding users (up to 5)
    for i in range(1, 6):
        success = db.add_user(f"user{i}", f"testuser{i}", f"yubikey{i}")
        assert success, f"Failed to add user {i}"

    # Test 6th user should fail
    success = db.add_user("user6", "testuser6", "yubikey6")
    assert not success, "Should not allow 6th user"

    # Test adding sessions
    for user_id in range(1, 4):  # 3 users
        for session_num in range(1, 6):  # 5 sessions each
            session = SessionRecord(
                session_id=f"session_{user_id}_{session_num}",
                user_id=f"user{user_id}",
                session_name=f"Test Session {session_num}",
                encrypted_data=b"encrypted_test_data",
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                metadata={"test": True, "session_num": session_num}
            )
            success = db.add_session(session)
            assert success, f"Failed to add session for user{user_id}"

    # Test retrieving sessions
    sessions = db.get_user_sessions("user1")
    assert len(sessions) == 5, f"Expected 5 sessions, got {len(sessions)}"

    # Test database stats
    stats = db.get_database_stats()
    logger.info(f"📊 Database stats: {stats}")

    assert stats['active_users'] == 5, "Should have 5 active users"
    assert stats['active_sessions'] == 15, "Should have 15 active sessions"

    logger.info("✅ All 5-user database tests passed!")

    return db


if __name__ == "__main__":
    test_5user_database()