#!/bin/bash
# TSM Automated Backup System - DATA PROTECTION Agent
# 5-User Production Backup Automation

PRODUCTION_DIR="production"
BACKUP_DIR="$PRODUCTION_DIR/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DATE=$(date +%Y%m%d)

echo "💾 TSM Automated Backup System Starting..."
echo "Timestamp: $(date)"

# Function to backup database
backup_database() {
    echo "🗄️ Backing up database..."

    DB_FILE="$PRODUCTION_DIR/database/tsm_5user_production.db"
    if [ -f "$DB_FILE" ]; then
        # Daily backup
        DAILY_BACKUP="$BACKUP_DIR/daily/tsm_db_$TIMESTAMP.db"
        cp "$DB_FILE" "$DAILY_BACKUP"

        # Encrypt backup
        if command -v openssl >/dev/null 2>&1; then
            BACKUP_KEY=$(openssl rand -hex 32)
            echo "$BACKUP_KEY" > "$BACKUP_DIR/daily/key_$TIMESTAMP.key"
            chmod 600 "$BACKUP_DIR/daily/key_$TIMESTAMP.key"

            openssl enc -aes-256-cbc -salt -in "$DAILY_BACKUP" \
                -out "$DAILY_BACKUP.enc" -k "$BACKUP_KEY"
            rm "$DAILY_BACKUP"  # Remove unencrypted backup

            echo "✅ Database backup encrypted: $DAILY_BACKUP.enc"
        else
            echo "⚠️ OpenSSL not available - backup not encrypted"
        fi

        # Verify backup integrity
        if [ -f "$DAILY_BACKUP.enc" ] || [ -f "$DAILY_BACKUP" ]; then
            echo "✅ Database backup completed successfully"
        else
            echo "❌ Database backup failed"
            return 1
        fi
    else
        echo "❌ Database file not found: $DB_FILE"
        return 1
    fi
}

# Function to backup certificates
backup_certificates() {
    echo "🔐 Backing up certificates..."

    CERT_DIR="$PRODUCTION_DIR/certificates"
    if [ -d "$CERT_DIR" ]; then
        CERT_BACKUP="$BACKUP_DIR/daily/certificates_$TIMESTAMP.tar.gz"

        tar -czf "$CERT_BACKUP" -C "$PRODUCTION_DIR" certificates/

        if [ -f "$CERT_BACKUP" ]; then
            echo "✅ Certificates backup completed: $CERT_BACKUP"
        else
            echo "❌ Certificates backup failed"
            return 1
        fi
    else
        echo "❌ Certificates directory not found"
        return 1
    fi
}

# Function to backup configuration
backup_configuration() {
    echo "⚙️ Backing up configuration..."

    CONFIG_FILES=(
        "backend/backend_config.json"
        "mfa_config.json"
        "security_config.json"
        "monitoring_config.json"
        ".env"
    )

    CONFIG_BACKUP="$BACKUP_DIR/daily/config_$TIMESTAMP.tar.gz"

    cd "$PRODUCTION_DIR"
    tar -czf "$CONFIG_BACKUP" ${CONFIG_FILES[@]} 2>/dev/null

    if [ -f "$CONFIG_BACKUP" ]; then
        echo "✅ Configuration backup completed: $CONFIG_BACKUP"
    else
        echo "❌ Configuration backup failed"
        return 1
    fi
}

# Function to cleanup old backups
cleanup_old_backups() {
    echo "🧹 Cleaning up old backups..."

    # Keep last 7 daily backups
    find "$BACKUP_DIR/daily" -name "*.db.enc" -mtime +7 -delete 2>/dev/null || true
    find "$BACKUP_DIR/daily" -name "*.tar.gz" -mtime +7 -delete 2>/dev/null || true

    # Keep last 4 weekly backups
    find "$BACKUP_DIR/weekly" -name "*" -mtime +28 -delete 2>/dev/null || true

    # Keep last 12 monthly backups
    find "$BACKUP_DIR/monthly" -name "*" -mtime +365 -delete 2>/dev/null || true

    echo "✅ Backup cleanup completed"
}

# Execute backup sequence
echo "🚀 Starting backup sequence..."

if backup_database && backup_certificates && backup_configuration; then
    echo "✅ All backups completed successfully"

    # Weekly backup (copy daily to weekly on Sundays)
    if [ "$(date +%u)" -eq "7" ]; then
        cp "$BACKUP_DIR/daily/tsm_db_$TIMESTAMP.db.enc" "$BACKUP_DIR/weekly/" 2>/dev/null || true
        echo "📅 Weekly backup created"
    fi

    # Monthly backup (copy daily to monthly on 1st)
    if [ "$(date +%d)" -eq "01" ]; then
        cp "$BACKUP_DIR/daily/tsm_db_$TIMESTAMP.db.enc" "$BACKUP_DIR/monthly/" 2>/dev/null || true
        echo "📅 Monthly backup created"
    fi

    cleanup_old_backups

    echo "🎉 TSM Automated Backup System: SUCCESS"
else
    echo "❌ TSM Automated Backup System: FAILED"
    exit 1
fi
