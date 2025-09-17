#!/usr/bin/env python3
"""
TSM Simple Storage - 5-User Deployment
Replaces complex distributed storage with simple local storage + backup

Phase 1: Eliminates enterprise complexity while maintaining data safety
"""

import os
import json
import shutil
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TSMSimpleStorage:
    """
    Simple storage system for 5-user TSM deployment

    Replaces complex distributed storage with:
    - Local file storage
    - Simple backup to cloud/external drive
    - No replication complexity
    - Sufficient for 5 users
    """

    def __init__(self, storage_dir: str = "tsm_storage", backup_dir: Optional[str] = None):
        """
        Initialize simple storage

        Args:
            storage_dir: Primary storage directory
            backup_dir: Optional backup directory (external drive/cloud mount)
        """
        self.storage_dir = Path(storage_dir)
        self.backup_dir = Path(backup_dir) if backup_dir else None

        # Create directories
        self.storage_dir.mkdir(exist_ok=True)
        (self.storage_dir / "sessions").mkdir(exist_ok=True)
        (self.storage_dir / "metadata").mkdir(exist_ok=True)

        if self.backup_dir:
            self.backup_dir.mkdir(exist_ok=True)

        logger.info(f"✅ Simple Storage initialized: {self.storage_dir}")

    def store_session(self, user_id: str, session_id: str, encrypted_data: bytes, metadata: Dict[str, Any] = None) -> bool:
        """
        Store encrypted session data

        Args:
            user_id: User identifier
            session_id: Session identifier
            encrypted_data: Encrypted session data
            metadata: Session metadata

        Returns:
            True if storage successful
        """
        try:
            # Create user directory
            user_dir = self.storage_dir / "sessions" / user_id
            user_dir.mkdir(exist_ok=True)

            # Store encrypted session data
            session_file = user_dir / f"{session_id}.bin"
            with open(session_file, "wb") as f:
                f.write(encrypted_data)

            # Store metadata
            if metadata:
                metadata_file = self.storage_dir / "metadata" / f"{session_id}.json"
                metadata['stored_at'] = datetime.now().isoformat()
                metadata['user_id'] = user_id
                metadata['file_hash'] = hashlib.sha256(encrypted_data).hexdigest()

                with open(metadata_file, "w") as f:
                    json.dump(metadata, f, indent=2)

            # Simple backup if configured
            if self.backup_dir:
                self._backup_session(session_file, metadata_file if metadata else None)

            logger.info(f"✅ Session stored: {user_id}/{session_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Storage failed for {user_id}/{session_id}: {e}")
            return False

    def retrieve_session(self, user_id: str, session_id: str) -> Optional[bytes]:
        """
        Retrieve encrypted session data

        Args:
            user_id: User identifier
            session_id: Session identifier

        Returns:
            Encrypted session data or None if not found
        """
        try:
            session_file = self.storage_dir / "sessions" / user_id / f"{session_id}.bin"

            if not session_file.exists():
                logger.warning(f"⚠️ Session not found: {user_id}/{session_id}")
                return None

            with open(session_file, "rb") as f:
                data = f.read()

            logger.info(f"✅ Session retrieved: {user_id}/{session_id}")
            return data

        except Exception as e:
            logger.error(f"❌ Retrieval failed for {user_id}/{session_id}: {e}")
            return None

    def list_user_sessions(self, user_id: str) -> List[str]:
        """
        List all sessions for a user

        Args:
            user_id: User identifier

        Returns:
            List of session IDs
        """
        try:
            user_dir = self.storage_dir / "sessions" / user_id

            if not user_dir.exists():
                return []

            sessions = []
            for session_file in user_dir.glob("*.bin"):
                session_id = session_file.stem
                sessions.append(session_id)

            sessions.sort()
            return sessions

        except Exception as e:
            logger.error(f"❌ Failed to list sessions for {user_id}: {e}")
            return []

    def delete_session(self, user_id: str, session_id: str) -> bool:
        """
        Delete a session

        Args:
            user_id: User identifier
            session_id: Session identifier

        Returns:
            True if deletion successful
        """
        try:
            session_file = self.storage_dir / "sessions" / user_id / f"{session_id}.bin"
            metadata_file = self.storage_dir / "metadata" / f"{session_id}.json"

            # Delete files
            if session_file.exists():
                session_file.unlink()

            if metadata_file.exists():
                metadata_file.unlink()

            logger.info(f"✅ Session deleted: {user_id}/{session_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Deletion failed for {user_id}/{session_id}: {e}")
            return False

    def _backup_session(self, session_file: Path, metadata_file: Optional[Path] = None):
        """Simple backup to backup directory"""
        if not self.backup_dir:
            return

        try:
            # Create backup structure
            backup_sessions = self.backup_dir / "sessions"
            backup_metadata = self.backup_dir / "metadata"
            backup_sessions.mkdir(exist_ok=True)
            backup_metadata.mkdir(exist_ok=True)

            # Copy session file maintaining directory structure
            relative_path = session_file.relative_to(self.storage_dir)
            backup_path = self.backup_dir / relative_path
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(session_file, backup_path)

            # Copy metadata if present
            if metadata_file and metadata_file.exists():
                backup_meta_path = backup_metadata / metadata_file.name
                shutil.copy2(metadata_file, backup_meta_path)

        except Exception as e:
            logger.error(f"❌ Backup failed: {e}")

    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics for 5-user deployment"""
        try:
            stats = {
                'storage_dir': str(self.storage_dir),
                'backup_dir': str(self.backup_dir) if self.backup_dir else None,
                'users': [],
                'total_sessions': 0,
                'total_size_mb': 0,
                'timestamp': datetime.now().isoformat()
            }

            # Calculate storage usage
            total_size = 0
            total_sessions = 0

            sessions_dir = self.storage_dir / "sessions"
            if sessions_dir.exists():
                for user_dir in sessions_dir.iterdir():
                    if user_dir.is_dir():
                        user_sessions = len(list(user_dir.glob("*.bin")))
                        user_size = sum(f.stat().st_size for f in user_dir.glob("*.bin"))

                        stats['users'].append({
                            'user_id': user_dir.name,
                            'sessions': user_sessions,
                            'size_mb': round(user_size / (1024 * 1024), 2)
                        })

                        total_sessions += user_sessions
                        total_size += user_size

            stats['total_sessions'] = total_sessions
            stats['total_size_mb'] = round(total_size / (1024 * 1024), 2)

            return stats

        except Exception as e:
            logger.error(f"❌ Storage stats error: {e}")
            return {'error': str(e)}

    def cleanup_old_sessions(self, days_old: int = 30) -> int:
        """
        Clean up old sessions (simple version for 5 users)

        Args:
            days_old: Delete sessions older than this many days

        Returns:
            Number of sessions cleaned up
        """
        try:
            cutoff_time = datetime.now() - timedelta(days=days_old)
            cleaned_count = 0

            sessions_dir = self.storage_dir / "sessions"
            if not sessions_dir.exists():
                return 0

            for user_dir in sessions_dir.iterdir():
                if user_dir.is_dir():
                    for session_file in user_dir.glob("*.bin"):
                        # Check file modification time
                        file_time = datetime.fromtimestamp(session_file.stat().st_mtime)
                        if file_time < cutoff_time:
                            session_id = session_file.stem
                            if self.delete_session(user_dir.name, session_id):
                                cleaned_count += 1

            logger.info(f"🧹 Cleaned up {cleaned_count} old sessions")
            return cleaned_count

        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")
            return 0


# Legacy interface compatibility
class StorageBackend:
    """Legacy compatibility interface"""
    def __init__(self):
        self._storage = TSMSimpleStorage()

    def store(self, key: str, data: bytes) -> bool:
        user_id, session_id = key.split('/', 1) if '/' in key else ('default', key)
        return self._storage.store_session(user_id, session_id, data)

    def retrieve(self, key: str) -> Optional[bytes]:
        user_id, session_id = key.split('/', 1) if '/' in key else ('default', key)
        return self._storage.retrieve_session(user_id, session_id)


def test_simple_storage():
    """Test simple storage implementation"""
    logger.info("🧪 Testing TSM Simple Storage...")

    # Initialize storage
    storage = TSMSimpleStorage("test_storage", "test_backup")

    # Test storing sessions for 3 users
    test_data = [
        ("user1", "session_001", b"encrypted_session_1", {"name": "Work Session"}),
        ("user1", "session_002", b"encrypted_session_2", {"name": "Personal Session"}),
        ("user2", "session_001", b"encrypted_session_3", {"name": "Main Session"}),
        ("user3", "session_001", b"encrypted_session_4", {"name": "Test Session"}),
    ]

    for user_id, session_id, data, metadata in test_data:
        success = storage.store_session(user_id, session_id, data, metadata)
        assert success, f"Failed to store {user_id}/{session_id}"

    # Test retrieval
    for user_id, session_id, expected_data, _ in test_data:
        retrieved = storage.retrieve_session(user_id, session_id)
        assert retrieved == expected_data, f"Data mismatch for {user_id}/{session_id}"

    # Test listing sessions
    user1_sessions = storage.list_user_sessions("user1")
    assert len(user1_sessions) == 2, f"Expected 2 sessions for user1, got {len(user1_sessions)}"

    # Test storage stats
    stats = storage.get_storage_stats()
    assert stats['total_sessions'] == 4, f"Expected 4 total sessions"
    logger.info(f"📊 Storage stats: {stats}")

    # Test legacy interface
    legacy = StorageBackend()
    success = legacy.store("user1/legacy_session", b"legacy_data")
    assert success, "Legacy storage failed"

    retrieved = legacy.retrieve("user1/legacy_session")
    assert retrieved == b"legacy_data", "Legacy retrieval failed"

    logger.info("✅ All simple storage tests passed!")
    logger.info("🎯 Storage system ready for 5-user deployment!")

    return storage


if __name__ == "__main__":
    # Test simple storage
    storage = test_simple_storage()

    # Clean up test files
    import shutil
    if Path("test_storage").exists():
        shutil.rmtree("test_storage")
    if Path("test_backup").exists():
        shutil.rmtree("test_backup")

    logger.info("🧹 Test cleanup completed")
    logger.info("🚀 Simple storage ready to replace enterprise storage!")