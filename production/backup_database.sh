#!/bin/bash
# TSM Database Backup Script
# INFRASTRUCTURE Agent - Production Database Management

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="./backups"
DB_FILE="./database/tsm_5user_production.db"
BACKUP_FILE="$BACKUP_DIR/tsm_backup_$TIMESTAMP.db"

mkdir -p "$BACKUP_DIR"

if [ -f "$DB_FILE" ]; then
    cp "$DB_FILE" "$BACKUP_FILE"
    echo "✅ Database backup created: $BACKUP_FILE"

    # Keep only last 10 backups
    ls -t "$BACKUP_DIR"/tsm_backup_*.db | tail -n +11 | xargs -r rm
    echo "🧹 Old backups cleaned up"
else
    echo "❌ Database file not found: $DB_FILE"
    exit 1
fi
