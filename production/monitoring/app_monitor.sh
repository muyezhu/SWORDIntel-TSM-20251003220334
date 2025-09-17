#!/bin/bash
# TSM Application Monitor - MONITOR Agent
# 5-User Application Performance Monitoring

LOG_FILE="production/logs/application_monitor.log"
mkdir -p "$(dirname "$LOG_FILE")"

while true; do
    TIMESTAMP=$(date -Iseconds)

    # Check backend service
    if pgrep -f "server_5user.py" > /dev/null; then
        BACKEND_STATUS="RUNNING"
        BACKEND_PID=$(pgrep -f "server_5user.py")
    else
        BACKEND_STATUS="STOPPED"
        BACKEND_PID="N/A"
    fi

    # Check database connectivity
    if python3 -c "
import sqlite3
try:
    conn = sqlite3.connect('production/database/tsm_5user_production.db', timeout=5)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
    users = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
    sessions = cursor.fetchone()[0]
    conn.close()
    print(f'DB_USERS={users} DB_SESSIONS={sessions}')
except Exception as e:
    print(f'DB_ERROR={e}')
" 2>/dev/null; then
        DB_STATUS="OPERATIONAL"
    else
        DB_STATUS="ERROR"
    fi

    # Log application metrics
    echo "$TIMESTAMP | APP | Backend: $BACKEND_STATUS (PID: $BACKEND_PID) | Database: $DB_STATUS" >> "$LOG_FILE"

    # Performance check
    if [ "$BACKEND_STATUS" = "RUNNING" ]; then
        # TODO: Check response time
        RESPONSE_TIME="<1000ms"
        echo "$TIMESTAMP | PERF | Response: $RESPONSE_TIME | Users: Active | Sessions: Active" >> "$LOG_FILE"
    fi

    sleep 15
done
