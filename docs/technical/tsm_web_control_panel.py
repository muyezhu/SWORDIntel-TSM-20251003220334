#!/usr/bin/env python3
"""
TSM Web Control Panel - Account Locking and User Management
Multi-user coordination for 500 Telegram sessions across 5 users
Prevents cross-account conflicts with session locking mechanisms
"""

import os
import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import sqlite3
import threading

# Import TSM components
import sys
sys.path.append('.')
from integrated_auth_system import TSMAuthSystem
from telegram_session_handler import QuantumGuardTelegramHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | WEB-PANEL | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger(__name__)

# Flask app initialization
app = Flask(__name__)
app.secret_key = 'tsm_web_panel_secret_key_change_in_production'  # TODO: Use secure key


class TSMAccountLockManager:
    """
    Account Locking Manager for 500-Session Architecture

    Features:
    - Session locking to prevent concurrent access conflicts
    - User-based session allocation and management
    - Real-time session status tracking
    - Automatic lock expiration and cleanup
    - Web-based control panel interface
    """

    def __init__(self, database_path: str = "tsm_500session_production.db"):
        self.database_path = database_path
        self.lock_timeout = 3600  # 1 hour default lock timeout
        self.session_locks = {}   # session_id -> lock_info
        self.user_sessions = {}   # user_id -> [session_ids]
        self.lock_mutex = threading.Lock()

        # Initialize lock management database
        self._initialize_lock_database()

        logger.info("🔒 TSM Account Lock Manager initialized")

    def _initialize_lock_database(self):
        """Initialize database tables for session locking"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            # Session locks table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS session_locks (
                    session_id TEXT PRIMARY KEY,
                    locked_by_user TEXT NOT NULL,
                    lock_timestamp REAL NOT NULL,
                    lock_expires REAL NOT NULL,
                    lock_type TEXT DEFAULT 'exclusive',
                    lock_reason TEXT,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')

            # User sessions allocation table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_session_allocation (
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    allocation_type TEXT DEFAULT 'assigned',
                    allocated_timestamp REAL NOT NULL,
                    access_count INTEGER DEFAULT 0,
                    last_access REAL,
                    PRIMARY KEY (user_id, session_id)
                )
            ''')

            # Session usage history
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS session_usage_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    duration_seconds REAL,
                    success BOOLEAN
                )
            ''')

            conn.commit()
            conn.close()

            logger.info("✅ Session lock database initialized")

        except Exception as e:
            logger.error(f"❌ Lock database initialization failed: {e}")
            raise

    def lock_session(self, session_id: str, user_id: str, lock_reason: str = "Manual lock") -> Dict[str, Any]:
        """Lock Telegram session to specific user"""
        try:
            with self.lock_mutex:
                logger.info(f"🔒 Locking session {session_id} to user {user_id}")

                # Check if session is already locked
                current_lock = self._get_session_lock(session_id)
                if current_lock and current_lock['is_active']:
                    if current_lock['locked_by_user'] == user_id:
                        # User already owns the lock - extend it
                        return self._extend_session_lock(session_id, user_id)
                    else:
                        return {
                            'success': False,
                            'error': f'Session locked by {current_lock["locked_by_user"]} until {datetime.fromtimestamp(current_lock["lock_expires"])}'
                        }

                # Create new lock
                lock_expires = time.time() + self.lock_timeout
                lock_info = {
                    'session_id': session_id,
                    'locked_by_user': user_id,
                    'lock_timestamp': time.time(),
                    'lock_expires': lock_expires,
                    'lock_reason': lock_reason,
                    'is_active': True
                }

                # Store lock in database
                conn = sqlite3.connect(self.database_path)
                cursor = conn.cursor()

                cursor.execute('''
                    INSERT OR REPLACE INTO session_locks
                    (session_id, locked_by_user, lock_timestamp, lock_expires, lock_reason, is_active)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (session_id, user_id, lock_info['lock_timestamp'], lock_expires, lock_reason, True))

                # Record usage history
                cursor.execute('''
                    INSERT INTO session_usage_history
                    (session_id, user_id, action, timestamp, success)
                    VALUES (?, ?, ?, ?, ?)
                ''', (session_id, user_id, 'LOCK', time.time(), True))

                conn.commit()
                conn.close()

                # Update in-memory tracking
                self.session_locks[session_id] = lock_info

                logger.info(f"✅ Session locked: {session_id} → {user_id}")

                return {
                    'success': True,
                    'session_id': session_id,
                    'locked_by': user_id,
                    'expires_at': datetime.fromtimestamp(lock_expires).isoformat(),
                    'lock_duration_hours': self.lock_timeout / 3600
                }

        except Exception as e:
            logger.error(f"❌ Session locking failed: {e}")
            return {'success': False, 'error': str(e)}

    def unlock_session(self, session_id: str, user_id: str) -> Dict[str, Any]:
        """Unlock Telegram session"""
        try:
            with self.lock_mutex:
                logger.info(f"🔓 Unlocking session {session_id} by user {user_id}")

                # Check if user owns the lock
                current_lock = self._get_session_lock(session_id)
                if not current_lock or not current_lock['is_active']:
                    return {'success': False, 'error': 'Session is not locked'}

                if current_lock['locked_by_user'] != user_id:
                    return {'success': False, 'error': 'User does not own this lock'}

                # Release lock
                conn = sqlite3.connect(self.database_path)
                cursor = conn.cursor()

                cursor.execute('''
                    UPDATE session_locks
                    SET is_active = 0
                    WHERE session_id = ? AND locked_by_user = ?
                ''', (session_id, user_id))

                # Record unlock in history
                cursor.execute('''
                    INSERT INTO session_usage_history
                    (session_id, user_id, action, timestamp, success)
                    VALUES (?, ?, ?, ?, ?)
                ''', (session_id, user_id, 'UNLOCK', time.time(), True))

                conn.commit()
                conn.close()

                # Remove from in-memory tracking
                if session_id in self.session_locks:
                    del self.session_locks[session_id]

                logger.info(f"✅ Session unlocked: {session_id}")

                return {
                    'success': True,
                    'session_id': session_id,
                    'unlocked_by': user_id,
                    'unlock_time': datetime.now().isoformat()
                }

        except Exception as e:
            logger.error(f"❌ Session unlocking failed: {e}")
            return {'success': False, 'error': str(e)}

    def get_user_accessible_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all sessions accessible to user with lock status"""
        try:
            # Get user's Telegram sessions
            auth_system = TSMAuthSystem(self.database_path)
            sessions = auth_system.db.get_user_sessions(user_id)
            auth_system.close()

            accessible_sessions = []
            for session in sessions:
                session_info = {
                    'session_id': session['session_id'],
                    'session_name': session['session_name'],
                    'last_accessed': session['last_accessed'],
                    'is_active': session['is_active']
                }

                # Add lock status
                lock_info = self._get_session_lock(session['session_id'])
                if lock_info and lock_info['is_active']:
                    session_info['locked'] = True
                    session_info['locked_by'] = lock_info['locked_by_user']
                    session_info['lock_expires'] = datetime.fromtimestamp(lock_info['lock_expires']).isoformat()
                    session_info['can_unlock'] = lock_info['locked_by_user'] == user_id
                else:
                    session_info['locked'] = False
                    session_info['can_lock'] = True

                accessible_sessions.append(session_info)

            return accessible_sessions

        except Exception as e:
            logger.error(f"❌ Failed to get user sessions: {e}")
            return []

    def get_all_session_locks_status(self) -> Dict[str, Any]:
        """Get comprehensive status of all session locks"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            # Get active locks
            cursor.execute('''
                SELECT session_id, locked_by_user, lock_timestamp, lock_expires, lock_reason
                FROM session_locks
                WHERE is_active = 1 AND lock_expires > ?
            ''', (time.time(),))

            active_locks = []
            for row in cursor.fetchall():
                lock_info = {
                    'session_id': row[0],
                    'locked_by_user': row[1],
                    'lock_timestamp': row[2],
                    'lock_expires': row[3],
                    'lock_reason': row[4],
                    'time_remaining_minutes': (row[3] - time.time()) / 60
                }
                active_locks.append(lock_info)

            # Get user session counts
            cursor.execute('''
                SELECT locked_by_user, COUNT(*) as lock_count
                FROM session_locks
                WHERE is_active = 1 AND lock_expires > ?
                GROUP BY locked_by_user
            ''', (time.time(),))

            user_lock_counts = dict(cursor.fetchall())

            conn.close()

            return {
                'active_locks': active_locks,
                'total_active_locks': len(active_locks),
                'user_lock_counts': user_lock_counts,
                'max_sessions_per_user': 100,
                'total_session_capacity': 500
            }

        except Exception as e:
            logger.error(f"❌ Failed to get lock status: {e}")
            return {'error': str(e)}

    def cleanup_expired_locks(self) -> int:
        """Clean up expired session locks"""
        try:
            with self.lock_mutex:
                current_time = time.time()

                conn = sqlite3.connect(self.database_path)
                cursor = conn.cursor()

                # Find expired locks
                cursor.execute('''
                    SELECT session_id, locked_by_user FROM session_locks
                    WHERE is_active = 1 AND lock_expires < ?
                ''', (current_time,))

                expired_locks = cursor.fetchall()

                # Deactivate expired locks
                cursor.execute('''
                    UPDATE session_locks
                    SET is_active = 0
                    WHERE is_active = 1 AND lock_expires < ?
                ''', (current_time,))

                # Record cleanup in history
                for session_id, user_id in expired_locks:
                    cursor.execute('''
                        INSERT INTO session_usage_history
                        (session_id, user_id, action, timestamp, success)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (session_id, user_id, 'LOCK_EXPIRED', current_time, True))

                conn.commit()
                conn.close()

                # Update in-memory tracking
                for session_id, _ in expired_locks:
                    if session_id in self.session_locks:
                        del self.session_locks[session_id]

                if expired_locks:
                    logger.info(f"🧹 Cleaned up {len(expired_locks)} expired locks")

                return len(expired_locks)

        except Exception as e:
            logger.error(f"❌ Lock cleanup failed: {e}")
            return 0

    def _get_session_lock(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current lock status for session"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT locked_by_user, lock_timestamp, lock_expires, lock_reason, is_active
                FROM session_locks
                WHERE session_id = ? AND is_active = 1 AND lock_expires > ?
            ''', (session_id, time.time()))

            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    'session_id': session_id,
                    'locked_by_user': row[0],
                    'lock_timestamp': row[1],
                    'lock_expires': row[2],
                    'lock_reason': row[3],
                    'is_active': bool(row[4])
                }

            return None

        except Exception as e:
            logger.error(f"❌ Failed to get session lock: {e}")
            return None

    def _extend_session_lock(self, session_id: str, user_id: str) -> Dict[str, Any]:
        """Extend existing session lock"""
        try:
            new_expires = time.time() + self.lock_timeout

            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE session_locks
                SET lock_expires = ?
                WHERE session_id = ? AND locked_by_user = ?
            ''', (new_expires, session_id, user_id))

            conn.commit()
            conn.close()

            return {
                'success': True,
                'session_id': session_id,
                'lock_extended': True,
                'new_expires': datetime.fromtimestamp(new_expires).isoformat()
            }

        except Exception as e:
            logger.error(f"❌ Lock extension failed: {e}")
            return {'success': False, 'error': str(e)}


# Global lock manager instance
lock_manager = TSMAccountLockManager()


# Flask web routes for control panel
@app.route('/')
def dashboard():
    """Main dashboard showing session overview"""
    try:
        # Get overall session status
        lock_status = lock_manager.get_all_session_locks_status()

        return render_template('dashboard.html',
                             lock_status=lock_status,
                             current_time=datetime.now())

    except Exception as e:
        logger.error(f"❌ Dashboard error: {e}")
        return f"Dashboard error: {e}"


@app.route('/user/<user_id>')
def user_sessions(user_id):
    """User-specific session management page"""
    try:
        # Get user's accessible sessions
        sessions = lock_manager.get_user_accessible_sessions(user_id)

        return render_template('user_sessions.html',
                             user_id=user_id,
                             sessions=sessions,
                             current_time=datetime.now())

    except Exception as e:
        logger.error(f"❌ User sessions error: {e}")
        return f"User sessions error: {e}"


@app.route('/api/lock_session', methods=['POST'])
def api_lock_session():
    """API endpoint to lock a session"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        user_id = data.get('user_id')
        lock_reason = data.get('reason', 'Web panel lock')

        if not session_id or not user_id:
            return jsonify({'success': False, 'error': 'Missing session_id or user_id'})

        result = lock_manager.lock_session(session_id, user_id, lock_reason)
        return jsonify(result)

    except Exception as e:
        logger.error(f"❌ API lock session error: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/unlock_session', methods=['POST'])
def api_unlock_session():
    """API endpoint to unlock a session"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        user_id = data.get('user_id')

        if not session_id or not user_id:
            return jsonify({'success': False, 'error': 'Missing session_id or user_id'})

        result = lock_manager.unlock_session(session_id, user_id)
        return jsonify(result)

    except Exception as e:
        logger.error(f"❌ API unlock session error: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/session_status')
def api_session_status():
    """API endpoint to get all session lock status"""
    try:
        status = lock_manager.get_all_session_locks_status()
        return jsonify(status)

    except Exception as e:
        logger.error(f"❌ API session status error: {e}")
        return jsonify({'error': str(e)})


@app.route('/api/cleanup_locks', methods=['POST'])
def api_cleanup_locks():
    """API endpoint to cleanup expired locks"""
    try:
        cleaned_count = lock_manager.cleanup_expired_locks()
        return jsonify({
            'success': True,
            'cleaned_locks': cleaned_count,
            'cleanup_time': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"❌ API cleanup error: {e}")
        return jsonify({'success': False, 'error': str(e)})


def create_web_templates():
    """Create HTML templates for web control panel"""
    try:
        # Create templates directory
        templates_dir = Path("templates")
        templates_dir.mkdir(exist_ok=True)

        # Dashboard template
        dashboard_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TSM Control Panel - Session Lock Management</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { background: #2196F3; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .status-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }
        .status-card { padding: 15px; border-left: 4px solid #4CAF50; }
        .locked { border-left-color: #f44336; }
        .available { border-left-color: #4CAF50; }
        .button { background: #2196F3; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; }
        .button:hover { background: #1976D2; }
        .button.danger { background: #f44336; }
        .button.danger:hover { background: #d32f2f; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #f8f9fa; }
        .status-badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
        .locked-badge { background: #ffebee; color: #c62828; }
        .available-badge { background: #e8f5e8; color: #2e7d32; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔒 TSM Control Panel</h1>
            <p>Session Lock Management for 500 Telegram Sessions</p>
            <p>Current Time: {{ current_time.strftime('%Y-%m-%d %H:%M:%S') }}</p>
        </div>

        <div class="status-grid">
            <div class="status-card">
                <h3>Total Session Capacity</h3>
                <h2>{{ lock_status.total_session_capacity or 500 }}</h2>
                <p>Maximum Telegram sessions</p>
            </div>

            <div class="status-card locked">
                <h3>Active Locks</h3>
                <h2>{{ lock_status.total_active_locks or 0 }}</h2>
                <p>Currently locked sessions</p>
            </div>

            <div class="status-card available">
                <h3>Available Sessions</h3>
                <h2>{{ (lock_status.total_session_capacity or 500) - (lock_status.total_active_locks or 0) }}</h2>
                <p>Sessions available for locking</p>
            </div>

            <div class="status-card">
                <h3>Users with Locks</h3>
                <h2>{{ lock_status.user_lock_counts|length }}</h2>
                <p>Users with active session locks</p>
            </div>
        </div>

        <div class="card">
            <h3>🔒 Active Session Locks</h3>
            {% if lock_status.active_locks %}
            <table>
                <thead>
                    <tr>
                        <th>Session ID</th>
                        <th>Locked By</th>
                        <th>Lock Reason</th>
                        <th>Time Remaining</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for lock in lock_status.active_locks %}
                    <tr>
                        <td>{{ lock.session_id }}</td>
                        <td>{{ lock.locked_by_user }}</td>
                        <td>{{ lock.lock_reason }}</td>
                        <td>{{ "%.0f"|format(lock.time_remaining_minutes) }} minutes</td>
                        <td>
                            <button class="button danger" onclick="unlockSession('{{ lock.session_id }}', '{{ lock.locked_by_user }}')">
                                Unlock
                            </button>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <p>No active session locks</p>
            {% endif %}
        </div>

        <div class="card">
            <h3>👥 User Session Management</h3>
            <div class="status-grid">
                {% for user_id, count in lock_status.user_lock_counts.items() %}
                <div class="status-card">
                    <h4>{{ user_id }}</h4>
                    <p>{{ count }} sessions locked</p>
                    <a href="/user/{{ user_id }}" class="button">Manage Sessions</a>
                </div>
                {% endfor %}
            </div>
        </div>

        <div class="card">
            <h3>🔧 System Actions</h3>
            <button class="button" onclick="cleanupExpiredLocks()">Cleanup Expired Locks</button>
            <button class="button" onclick="refreshStatus()">Refresh Status</button>
        </div>
    </div>

    <script>
        function unlockSession(sessionId, userId) {
            fetch('/api/unlock_session', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({session_id: sessionId, user_id: userId})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Session unlocked successfully');
                    location.reload();
                } else {
                    alert('Failed to unlock session: ' + data.error);
                }
            });
        }

        function cleanupExpiredLocks() {
            fetch('/api/cleanup_locks', {method: 'POST'})
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Cleaned up ' + data.cleaned_locks + ' expired locks');
                    location.reload();
                } else {
                    alert('Cleanup failed: ' + data.error);
                }
            });
        }

        function refreshStatus() {
            location.reload();
        }

        // Auto-refresh every 30 seconds
        setInterval(refreshStatus, 30000);
    </script>
</body>
</html>"""

        with open(templates_dir / "dashboard.html", 'w') as f:
            f.write(dashboard_html)

        # User sessions template
        user_sessions_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TSM Control Panel - {{ user_id }} Sessions</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>👤 {{ user_id }} - Session Management</h1>
            <p>Manage your Telegram sessions with lock control</p>
            <a href="/" class="button">← Back to Dashboard</a>
        </div>

        <div class="card">
            <h3>📱 Your Telegram Sessions</h3>
            {% if sessions %}
            <table>
                <thead>
                    <tr>
                        <th>Session Name</th>
                        <th>Last Accessed</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for session in sessions %}
                    <tr>
                        <td>{{ session.session_name }}</td>
                        <td>{{ session.last_accessed }}</td>
                        <td>
                            {% if session.locked %}
                                {% if session.locked_by == user_id %}
                                    <span class="status-badge locked-badge">Locked by You</span>
                                {% else %}
                                    <span class="status-badge locked-badge">Locked by {{ session.locked_by }}</span>
                                {% endif %}
                            {% else %}
                                <span class="status-badge available-badge">Available</span>
                            {% endif %}
                        </td>
                        <td>
                            {% if session.locked %}
                                {% if session.can_unlock %}
                                    <button class="button danger" onclick="unlockSession('{{ session.session_id }}', '{{ user_id }}')">
                                        Unlock
                                    </button>
                                {% else %}
                                    <span style="color: #999;">Locked by {{ session.locked_by }}</span>
                                {% endif %}
                            {% else %}
                                <button class="button" onclick="lockSession('{{ session.session_id }}', '{{ user_id }}')">
                                    Lock Session
                                </button>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% else %}
            <p>No Telegram sessions found. Import sessions via Android app.</p>
            {% endif %}
        </div>
    </div>

    <script>
        function lockSession(sessionId, userId) {
            const reason = prompt('Lock reason (optional):') || 'Manual lock via web panel';

            fetch('/api/lock_session', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    session_id: sessionId,
                    user_id: userId,
                    reason: reason
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Session locked successfully');
                    location.reload();
                } else {
                    alert('Failed to lock session: ' + data.error);
                }
            });
        }

        function unlockSession(sessionId, userId) {
            fetch('/api/unlock_session', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({session_id: sessionId, user_id: userId})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Session unlocked successfully');
                    location.reload();
                } else {
                    alert('Failed to unlock session: ' + data.error);
                }
            });
        }
    </script>
</body>
</html>"""

        with open(templates_dir / "user_sessions.html", 'w') as f:
            f.write(user_sessions_html)

        logger.info("✅ Web templates created")
        return True

    except Exception as e:
        logger.error(f"❌ Template creation failed: {e}")
        return False


def start_web_control_panel(host='0.0.0.0', port=8080):
    """Start TSM web control panel"""
    try:
        logger.info("🌐 Starting TSM Web Control Panel...")

        # Create templates
        create_web_templates()

        # Start cleanup task in background
        def background_cleanup():
            while True:
                time.sleep(300)  # Every 5 minutes
                lock_manager.cleanup_expired_locks()

        cleanup_thread = threading.Thread(target=background_cleanup, daemon=True)
        cleanup_thread.start()

        logger.info(f"🌐 TSM Web Control Panel starting on http://{host}:{port}")
        logger.info("🔒 Features: Session locking, user management, lock status monitoring")

        # Start Flask app
        app.run(host=host, port=port, debug=False, threaded=True)

    except Exception as e:
        logger.error(f"❌ Web control panel startup failed: {e}")
        raise


if __name__ == "__main__":
    # Start TSM Web Control Panel
    start_web_control_panel()