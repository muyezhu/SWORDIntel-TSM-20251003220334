#!/bin/bash
# TSM Database Management - DEPLOYER Agent
# 5-User Production Database

DB_DIR="production/database"
DB_FILE="$DB_DIR/tsm_5user_production.db"
BACKUP_DIR="$DB_DIR/backups"

mkdir -p "$BACKUP_DIR"

case "$1" in
    start)
        echo "🗄️ Database service: READY"
        echo "📊 Database: $DB_FILE"
        if [ -f "$DB_FILE" ]; then
            DB_SIZE=$(du -h "$DB_FILE" | cut -f1)
            echo "📈 Database size: $DB_SIZE"
        fi
        ;;
    backup)
        TIMESTAMP=$(date +%Y%m%d_%H%M%S)
        BACKUP_FILE="$BACKUP_DIR/tsm_backup_$TIMESTAMP.db"

        if [ -f "$DB_FILE" ]; then
            cp "$DB_FILE" "$BACKUP_FILE"
            echo "✅ Database backup created: $BACKUP_FILE"
        else
            echo "❌ Database file not found"
            exit 1
        fi
        ;;
    status)
        if [ -f "$DB_FILE" ]; then
            echo "✅ Database: OPERATIONAL"
            python3 -c "
import sqlite3
conn = sqlite3.connect('$DB_FILE')
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
users = cursor.fetchone()[0]
cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
sessions = cursor.fetchone()[0]
print(f'👥 Users: {users}/5')
print(f'📄 Sessions: {sessions}')
conn.close()
"
        else
            echo "❌ Database: NOT FOUND"
        fi
        ;;
    *)
        echo "Usage: $0 {start|backup|status}"
        exit 1
        ;;
esac
