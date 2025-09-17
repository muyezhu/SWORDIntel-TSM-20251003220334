#!/bin/bash
# TSM Database Monitor - MONITOR Agent
# 5-User Database Performance and Health Monitoring

LOG_FILE="production/logs/database_monitor.log"
DB_FILE="production/database/tsm_5user_production.db"

mkdir -p "$(dirname "$LOG_FILE")"

while true; do
    TIMESTAMP=$(date -Iseconds)

    if [ -f "$DB_FILE" ]; then
        # Database size monitoring
        DB_SIZE=$(du -h "$DB_FILE" | cut -f1)
        DB_SIZE_BYTES=$(stat -c%s "$DB_FILE" 2>/dev/null || stat -f%z "$DB_FILE" 2>/dev/null)

        # Database statistics
        DB_STATS=$(python3 -c "
import sqlite3
try:
    conn = sqlite3.connect('$DB_FILE', timeout=5)
    cursor = conn.cursor()

    # User statistics
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
    active_users = cursor.fetchone()[0]

    # Session statistics
    cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
    active_sessions = cursor.fetchone()[0]

    # Sessions per user
    cursor.execute('''
        SELECT u.username, COUNT(s.session_id) as session_count
        FROM users u
        LEFT JOIN sessions s ON u.user_id = s.user_id AND s.is_active = 1
        WHERE u.is_active = 1
        GROUP BY u.user_id, u.username
    ''')
    sessions_per_user = cursor.fetchall()

    conn.close()

    print(f'USERS={active_users} SESSIONS={active_sessions}')
    for username, count in sessions_per_user:
        print(f'USER_{username.upper()}_SESSIONS={count}')

except Exception as e:
    print(f'DB_ERROR={e}')
" 2>/dev/null)

        # Log database metrics
        echo "$TIMESTAMP | DATABASE | Size: $DB_SIZE | $DB_STATS" >> "$LOG_FILE"

        # Check 5-user limits
        USER_COUNT=$(echo "$DB_STATS" | grep -o "USERS=[0-9]*" | cut -d= -f2)
        if [ "$USER_COUNT" -gt "5" ] 2>/dev/null; then
            echo "$TIMESTAMP | ALERT | User limit exceeded: $USER_COUNT > 5" >> "$LOG_FILE"
        fi

        # Check session limits per user
        echo "$DB_STATS" | grep "USER_.*_SESSIONS=" | while read -r line; do
            SESSION_COUNT=$(echo "$line" | cut -d= -f2)
            USERNAME=$(echo "$line" | sed 's/USER_\(.*\)_SESSIONS=.*/\1/')
            if [ "$SESSION_COUNT" -gt "20" ] 2>/dev/null; then
                echo "$TIMESTAMP | ALERT | Session limit exceeded for $USERNAME: $SESSION_COUNT > 20" >> "$LOG_FILE"
            fi
        done

    else
        echo "$TIMESTAMP | ERROR | Database file not found: $DB_FILE" >> "$LOG_FILE"
    fi

    sleep 30
done
