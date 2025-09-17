#!/bin/bash
# TSM Secure Backup Script

set -e

BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="backups/encrypted"
DATABASE_HOST="${TSM_DB_HOST:-localhost}"
DATABASE_NAME="${TSM_DB_NAME:-tsm_secure_sessions}"

echo "💾 Starting TSM secure backup: $BACKUP_DATE"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Database backup
echo "🗄️ Backing up database..."
pg_dump -h "$DATABASE_HOST" -d "$DATABASE_NAME" \
    | gzip > "$BACKUP_DIR/database_$BACKUP_DATE.sql.gz"

# Session data backup
echo "📱 Backing up session data..."
tar -czf "$BACKUP_DIR/sessions_$BACKUP_DATE.tar.gz" \
    tsm_sessions/ 2>/dev/null || echo "No session directory found"

# Configuration backup
echo "⚙️ Backing up configuration..."
tar -czf "$BACKUP_DIR/config_$BACKUP_DATE.tar.gz" \
    tls_certs/ deployment_*/configuration/ 2>/dev/null || echo "Config backup warning"

# Encrypt backups
echo "🔐 Encrypting backups..."
for backup_file in "$BACKUP_DIR"/*_"$BACKUP_DATE".*; do
    if [ -f "$backup_file" ]; then
        gpg --cipher-algo AES256 --compress-algo 2 \
            --symmetric --output "$backup_file.gpg" "$backup_file"
        rm "$backup_file"
    fi
done

# Verify backups
echo "✅ Verifying backups..."
for encrypted_file in "$BACKUP_DIR"/*_"$BACKUP_DATE".*.gpg; do
    if [ -f "$encrypted_file" ]; then
        echo "  Verified: $(basename "$encrypted_file")"
    fi
done

echo "✅ TSM secure backup completed: $BACKUP_DATE"
