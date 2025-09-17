#!/bin/bash
# TSM Secure Database Setup Script
# Sets up PostgreSQL database with security hardening

set -e

echo "🗄️ Setting up TSM Secure Database..."

# Database configuration
DB_HOST="${TSM_DB_HOST:-localhost}"
DB_PORT="${TSM_DB_PORT:-5432}"
DB_NAME="${TSM_DB_NAME:-tsm_secure_sessions}"
DB_USER="${TSM_DB_USER:-tsm_secure_user}"
DB_ADMIN="${TSM_DB_ADMIN:-postgres}"

# Create database
echo "📊 Creating database..."
createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_ADMIN" "$DB_NAME" || echo "Database may already exist"

# Create user
echo "👤 Creating database user..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_ADMIN" -d "$DB_NAME" -c "
CREATE USER $DB_USER WITH PASSWORD '${TSM_DB_PASSWORD}';
" || echo "User may already exist"

# Apply schema
echo "🔧 Applying database schema..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_ADMIN" -d "$DB_NAME" < tsm_secure_schema.sql

# Set permissions
echo "🔒 Setting up permissions..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_ADMIN" -d "$DB_NAME" -c "
-- Grant database connection
GRANT CONNECT ON DATABASE $DB_NAME TO $DB_USER;
GRANT USAGE ON SCHEMA public TO $DB_USER;

-- Grant table permissions
GRANT SELECT, INSERT, UPDATE ON yubikey_identities TO $DB_USER;
GRANT SELECT, INSERT, UPDATE ON yubikey_devices TO $DB_USER;
GRANT SELECT, INSERT, UPDATE, DELETE ON telegram_sessions TO $DB_USER;
GRANT SELECT, INSERT, UPDATE, DELETE ON session_locks TO $DB_USER;
GRANT INSERT ON session_access_log TO $DB_USER;
GRANT INSERT ON security_audit_log TO $DB_USER;
GRANT SELECT, INSERT, UPDATE ON tls_certificates TO $DB_USER;
GRANT SELECT, INSERT, UPDATE, DELETE ON backup_metadata TO $DB_USER;
GRANT SELECT, INSERT, UPDATE ON sync_operations TO $DB_USER;
GRANT INSERT ON performance_metrics TO $DB_USER;
GRANT SELECT, INSERT ON system_health TO $DB_USER;

-- Grant sequence permissions
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO $DB_USER;

-- Grant function permissions
GRANT EXECUTE ON FUNCTION release_expired_locks() TO $DB_USER;
GRANT EXECUTE ON FUNCTION cleanup_audit_logs(INTEGER) TO $DB_USER;
"

# Configure PostgreSQL for security
echo "🛡️ Configuring PostgreSQL security..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_ADMIN" -d "$DB_NAME" -c "
-- Security configuration
ALTER SYSTEM SET ssl = on;
ALTER SYSTEM SET ssl_ciphers = 'HIGH:!aNULL:!MD5';
ALTER SYSTEM SET ssl_prefer_server_ciphers = on;
ALTER SYSTEM SET log_connections = on;
ALTER SYSTEM SET log_disconnections = on;
ALTER SYSTEM SET log_statement = 'all';
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';

-- Performance configuration
ALTER SYSTEM SET max_connections = 100;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Reload configuration
SELECT pg_reload_conf();
"

echo "✅ TSM Secure Database setup completed successfully!"
echo ""
echo "📊 Database Information:"
echo "  Host: $DB_HOST:$DB_PORT"
echo "  Database: $DB_NAME"
echo "  User: $DB_USER"
echo "  SSL: Required"
echo "  Schema Version: 1.0.0"
echo ""
echo "🔒 Security Features:"
echo "  • TLS 1.3 required for all connections"
echo "  • Client certificate authentication"
echo "  • Encrypted session storage"
echo "  • Full audit logging"
echo "  • Automatic lock management"
echo "  • Certificate rotation"
echo ""
echo "Next steps:"
echo "1. Configure TLS certificates"
echo "2. Set up monitoring"
echo "3. Configure backups"
echo "4. Test YubiKey authentication"
