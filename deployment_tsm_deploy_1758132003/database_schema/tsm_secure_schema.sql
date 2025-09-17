
-- TSM Secure Database Schema v1.0.0
-- Production PostgreSQL schema for 500-session TSM with YubiKey security

-- ============================================================================
-- EXTENSIONS AND CONFIGURATION
-- ============================================================================

-- Required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Security settings
SET log_statement = 'all';
SET log_connections = true;
SET log_disconnections = true;

-- ============================================================================
-- YUBIKEY IDENTITY MANAGEMENT
-- ============================================================================

-- YubiKey identities (primary authentication entities)
CREATE TABLE yubikey_identities (
    yubikey_id VARCHAR(64) PRIMARY KEY,
    yubikey_serial VARCHAR(32) UNIQUE NOT NULL,
    display_name VARCHAR(255),

    -- Enrollment and usage tracking
    first_enrolled TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_authentication TIMESTAMP WITH TIME ZONE,
    total_logins INTEGER DEFAULT 0,
    failed_login_attempts INTEGER DEFAULT 0,
    last_failed_login TIMESTAMP WITH TIME ZONE,

    -- Account status and limits
    account_status VARCHAR(20) DEFAULT 'active' CHECK (account_status IN ('active', 'locked', 'suspended', 'disabled')),
    session_limit INTEGER DEFAULT 100,
    current_session_count INTEGER DEFAULT 0,

    -- Security metadata
    security_level VARCHAR(20) DEFAULT 'standard' CHECK (security_level IN ('standard', 'high', 'critical')),
    require_touch_for_sensitive BOOLEAN DEFAULT true,
    max_device_count INTEGER DEFAULT 3,

    -- Profile and preferences (encrypted JSON)
    user_profile TEXT, -- Encrypted JSON data
    preferences TEXT,  -- Encrypted JSON data

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(64) DEFAULT 'system',
    updated_by VARCHAR(64)
);

-- YubiKey devices (multiple devices per identity)
CREATE TABLE yubikey_devices (
    device_id VARCHAR(64) PRIMARY KEY,
    yubikey_identity VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id) ON DELETE CASCADE,

    -- Device information
    device_serial VARCHAR(32) NOT NULL,
    device_type VARCHAR(50), -- 'YubiKey 5C', 'YubiKey 5 NFC', etc.
    device_version VARCHAR(20),
    firmware_version VARCHAR(20),

    -- Device status
    device_status VARCHAR(20) DEFAULT 'active' CHECK (device_status IN ('active', 'backup', 'revoked', 'lost')),
    is_primary_device BOOLEAN DEFAULT false,

    -- Usage tracking
    enrolled_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_used TIMESTAMP WITH TIME ZONE,
    usage_count INTEGER DEFAULT 0,
    last_successful_auth TIMESTAMP WITH TIME ZONE,
    last_failed_auth TIMESTAMP WITH TIME ZONE,

    -- Security metadata
    device_fingerprint TEXT, -- Unique device characteristics
    certificate_serial VARCHAR(64),
    certificate_expiry TIMESTAMP WITH TIME ZONE,

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    UNIQUE(device_serial, yubikey_identity)
);

-- ============================================================================
-- ENCRYPTED SESSION STORAGE
-- ============================================================================

-- Telegram sessions with encryption
CREATE TABLE telegram_sessions (
    session_id VARCHAR(64) PRIMARY KEY,
    owner_yubikey_id VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id) ON DELETE CASCADE,

    -- Session identification
    session_name VARCHAR(255) NOT NULL,
    telegram_phone VARCHAR(20),
    telegram_username VARCHAR(50),
    telegram_user_id BIGINT,

    -- Session data (encrypted)
    session_data_encrypted BYTEA NOT NULL, -- Encrypted Telegram session file
    session_metadata TEXT, -- Encrypted JSON metadata
    encryption_algorithm VARCHAR(50) NOT NULL DEFAULT 'AES-256-GCM',
    encryption_key_hash VARCHAR(64) NOT NULL, -- Hash of encryption key
    iv_nonce BYTEA NOT NULL, -- Initialization vector/nonce
    auth_tag BYTEA, -- Authentication tag for AEAD

    -- Storage metadata
    original_size BIGINT NOT NULL,
    compressed_size BIGINT,
    compression_algorithm VARCHAR(20) DEFAULT 'zstd',
    data_integrity_hash VARCHAR(64) NOT NULL, -- SHA-256 of original data

    -- Access and status
    session_status VARCHAR(20) DEFAULT 'active' CHECK (session_status IN ('active', 'archived', 'deleted')),
    is_locked BOOLEAN DEFAULT false,
    locked_by_yubikey VARCHAR(64) REFERENCES yubikey_identities(yubikey_id),
    locked_timestamp TIMESTAMP WITH TIME ZONE,
    lock_reason TEXT,
    lock_expires TIMESTAMP WITH TIME ZONE,

    -- Usage tracking
    last_accessed TIMESTAMP WITH TIME ZONE,
    access_count INTEGER DEFAULT 0,
    last_sync_timestamp TIMESTAMP WITH TIME ZONE,
    sync_source VARCHAR(50), -- 'android_app', 'web_panel', 'api'

    -- Performance metadata
    storage_location VARCHAR(100), -- Physical storage location/partition
    backup_status VARCHAR(20) DEFAULT 'pending' CHECK (backup_status IN ('pending', 'backed_up', 'failed')),
    last_backup_timestamp TIMESTAMP WITH TIME ZONE,

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(64) DEFAULT 'system',
    updated_by VARCHAR(64)
);

-- ============================================================================
-- SESSION ACCESS CONTROL
-- ============================================================================

-- Session locks for multi-user coordination
CREATE TABLE session_locks (
    lock_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(64) NOT NULL REFERENCES telegram_sessions(session_id) ON DELETE CASCADE,
    locked_by_yubikey VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id),

    -- Lock details
    lock_type VARCHAR(20) NOT NULL CHECK (lock_type IN ('read', 'write', 'exclusive', 'backup')),
    lock_reason TEXT,
    lock_source VARCHAR(50), -- 'web_panel', 'android_app', 'api'

    -- Lock timing
    locked_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    lock_duration_seconds INTEGER DEFAULT 3600, -- 1 hour default
    lock_expires TIMESTAMP WITH TIME ZONE,
    auto_release BOOLEAN DEFAULT true,

    -- Lock status
    lock_status VARCHAR(20) DEFAULT 'active' CHECK (lock_status IN ('active', 'released', 'expired', 'forced_release')),
    released_timestamp TIMESTAMP WITH TIME ZONE,
    released_by_yubikey VARCHAR(64) REFERENCES yubikey_identities(yubikey_id),
    release_reason TEXT,

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Session access history
CREATE TABLE session_access_log (
    access_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(64) NOT NULL REFERENCES telegram_sessions(session_id) ON DELETE CASCADE,
    accessed_by_yubikey VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id),

    -- Access details
    access_type VARCHAR(20) NOT NULL CHECK (access_type IN ('read', 'write', 'download', 'sync', 'backup', 'delete')),
    access_source VARCHAR(50) NOT NULL, -- 'web_panel', 'android_app', 'api'
    client_ip INET,
    user_agent TEXT,

    -- Request details
    request_size BIGINT,
    response_size BIGINT,
    operation_duration_ms INTEGER,

    -- Result
    access_result VARCHAR(20) NOT NULL CHECK (access_result IN ('success', 'denied', 'error', 'timeout')),
    error_message TEXT,

    -- Security context
    tls_version VARCHAR(10),
    certificate_fingerprint VARCHAR(64),
    yubikey_device_used VARCHAR(64) REFERENCES yubikey_devices(device_id),

    -- Audit fields
    access_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================================
-- SECURITY AND AUDIT
-- ============================================================================

-- Security events and audit trail
CREATE TABLE security_audit_log (
    audit_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Event identification
    event_type VARCHAR(50) NOT NULL, -- 'authentication', 'authorization', 'session_access', 'admin_action'
    event_category VARCHAR(30) NOT NULL, -- 'security', 'access', 'admin', 'error'
    event_severity VARCHAR(20) NOT NULL CHECK (event_severity IN ('info', 'warning', 'error', 'critical')),

    -- Entity information
    yubikey_identity VARCHAR(64) REFERENCES yubikey_identities(yubikey_id),
    yubikey_device VARCHAR(64) REFERENCES yubikey_devices(device_id),
    session_id VARCHAR(64) REFERENCES telegram_sessions(session_id),

    -- Event details
    event_description TEXT NOT NULL,
    event_data TEXT, -- JSON data with event-specific information

    -- Network and client information
    client_ip INET,
    user_agent TEXT,
    tls_version VARCHAR(10),
    certificate_fingerprint VARCHAR(64),

    -- Request context
    request_id VARCHAR(64),
    endpoint VARCHAR(255),
    http_method VARCHAR(10),
    response_status INTEGER,

    -- Security analysis
    threat_score INTEGER DEFAULT 0 CHECK (threat_score >= 0 AND threat_score <= 100),
    threat_indicators TEXT[], -- Array of threat indicators
    geo_location VARCHAR(100),

    -- Audit fields
    event_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    recorded_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Certificate management
CREATE TABLE tls_certificates (
    cert_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    yubikey_identity VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id),

    -- Certificate details
    certificate_type VARCHAR(20) NOT NULL CHECK (certificate_type IN ('client', 'server', 'ca')),
    certificate_serial VARCHAR(64) NOT NULL,
    certificate_fingerprint VARCHAR(64) NOT NULL,

    -- Certificate content (PEM format)
    certificate_pem TEXT NOT NULL,
    private_key_encrypted TEXT, -- Encrypted private key

    -- Validity
    valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
    valid_until TIMESTAMP WITH TIME ZONE NOT NULL,
    is_revoked BOOLEAN DEFAULT false,
    revoked_timestamp TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,

    -- Usage tracking
    issued_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_used TIMESTAMP WITH TIME ZONE,
    usage_count INTEGER DEFAULT 0,

    -- Certificate authority information
    issuer_name TEXT,
    issuer_fingerprint VARCHAR(64),
    certificate_chain TEXT[], -- Array of CA certificates

    -- Auto-rotation
    auto_rotate BOOLEAN DEFAULT true,
    rotation_days_before_expiry INTEGER DEFAULT 30,
    next_rotation_check TIMESTAMP WITH TIME ZONE,

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================================
-- BACKUP AND SYNCHRONIZATION
-- ============================================================================

-- Backup metadata and tracking
CREATE TABLE backup_metadata (
    backup_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    yubikey_identity VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id),

    -- Backup details
    backup_type VARCHAR(20) NOT NULL CHECK (backup_type IN ('full', 'incremental', 'differential')),
    backup_status VARCHAR(20) DEFAULT 'in_progress' CHECK (backup_status IN ('in_progress', 'completed', 'failed', 'corrupted')),
    backup_scope VARCHAR(30) NOT NULL, -- 'all_sessions', 'single_session', 'identity_data'

    -- Storage details
    backup_storage_type VARCHAR(30) NOT NULL, -- 'local_encrypted', 'cloud_encrypted', 'offline_storage'
    backup_location TEXT NOT NULL,
    backup_filename VARCHAR(255),

    -- Size and compression
    original_size BIGINT,
    compressed_size BIGINT,
    compression_ratio DECIMAL(5,2),
    compression_algorithm VARCHAR(20) DEFAULT 'zstd',

    -- Encryption
    encryption_algorithm VARCHAR(50) NOT NULL DEFAULT 'AES-256-GCM',
    encryption_key_hash VARCHAR(64) NOT NULL,
    iv_nonce BYTEA NOT NULL,
    integrity_hash VARCHAR(64) NOT NULL, -- SHA-256 of backup file

    -- Sessions included in backup
    session_count INTEGER DEFAULT 0,
    session_ids TEXT[], -- Array of session IDs included

    -- Timing
    backup_started TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    backup_completed TIMESTAMP WITH TIME ZONE,
    backup_duration_seconds INTEGER,

    -- Verification
    verification_status VARCHAR(20) DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'failed')),
    verification_timestamp TIMESTAMP WITH TIME ZONE,
    verification_errors TEXT[],

    -- Retention
    retention_policy VARCHAR(50) DEFAULT 'standard_90days',
    expires_timestamp TIMESTAMP WITH TIME ZONE,
    auto_delete BOOLEAN DEFAULT true,

    -- Recovery testing
    last_recovery_test TIMESTAMP WITH TIME ZONE,
    recovery_test_result VARCHAR(20),

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Synchronization status tracking
CREATE TABLE sync_operations (
    sync_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    yubikey_identity VARCHAR(64) NOT NULL REFERENCES yubikey_identities(yubikey_id),

    -- Sync details
    sync_type VARCHAR(20) NOT NULL CHECK (sync_type IN ('upload', 'download', 'bidirectional')),
    sync_source VARCHAR(50) NOT NULL, -- 'android_app', 'web_panel', 'api'
    sync_destination VARCHAR(50) NOT NULL, -- 'remote_database', 'local_storage', 'backup_system'

    -- Operation status
    sync_status VARCHAR(20) DEFAULT 'in_progress' CHECK (sync_status IN ('in_progress', 'completed', 'failed', 'cancelled')),
    sync_result TEXT,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,

    -- Data scope
    session_count INTEGER DEFAULT 0,
    total_size_bytes BIGINT DEFAULT 0,
    transferred_bytes BIGINT DEFAULT 0,
    transfer_rate_mbps DECIMAL(10,2),

    -- Timing
    sync_started TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    sync_completed TIMESTAMP WITH TIME ZONE,
    sync_duration_seconds INTEGER,

    -- Network and performance
    client_ip INET,
    bandwidth_limit_mbps INTEGER,
    compression_enabled BOOLEAN DEFAULT true,

    -- Conflict resolution
    conflicts_detected INTEGER DEFAULT 0,
    conflicts_resolved INTEGER DEFAULT 0,
    conflict_resolution_strategy VARCHAR(30), -- 'client_wins', 'server_wins', 'manual'

    -- Audit fields
    created_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================================
-- PERFORMANCE AND MONITORING
-- ============================================================================

-- Database performance metrics
CREATE TABLE performance_metrics (
    metric_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Metric identification
    metric_type VARCHAR(50) NOT NULL, -- 'query_performance', 'connection_pool', 'storage_usage'
    metric_name VARCHAR(100) NOT NULL,
    metric_category VARCHAR(30) NOT NULL, -- 'database', 'application', 'security'

    -- Metric values
    metric_value DECIMAL(15,4),
    metric_unit VARCHAR(20), -- 'ms', 'bytes', 'count', 'percentage'
    metric_threshold DECIMAL(15,4),
    threshold_exceeded BOOLEAN DEFAULT false,

    -- Context
    yubikey_identity VARCHAR(64) REFERENCES yubikey_identities(yubikey_id),
    session_id VARCHAR(64) REFERENCES telegram_sessions(session_id),
    operation_type VARCHAR(50),

    -- Additional data
    metric_data TEXT, -- JSON data with additional metric information

    -- Timing
    measurement_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    measurement_duration_ms INTEGER
);

-- System health monitoring
CREATE TABLE system_health (
    health_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Health check details
    component_name VARCHAR(50) NOT NULL, -- 'database', 'tls_certificates', 'yubikey_auth'
    health_status VARCHAR(20) NOT NULL CHECK (health_status IN ('healthy', 'warning', 'critical', 'offline')),
    health_score INTEGER CHECK (health_score >= 0 AND health_score <= 100),

    -- Check results
    check_results TEXT, -- JSON data with detailed check results
    issues_detected TEXT[],
    recommendations TEXT[],

    -- Timing
    check_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    check_duration_ms INTEGER,
    next_check_due TIMESTAMP WITH TIME ZONE
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================================

-- YubiKey identity indexes
CREATE INDEX idx_yubikey_identities_serial ON yubikey_identities(yubikey_serial);
CREATE INDEX idx_yubikey_identities_status ON yubikey_identities(account_status);
CREATE INDEX idx_yubikey_identities_last_auth ON yubikey_identities(last_authentication);

-- YubiKey device indexes
CREATE INDEX idx_yubikey_devices_identity ON yubikey_devices(yubikey_identity);
CREATE INDEX idx_yubikey_devices_serial ON yubikey_devices(device_serial);
CREATE INDEX idx_yubikey_devices_status ON yubikey_devices(device_status);

-- Telegram session indexes
CREATE INDEX idx_telegram_sessions_owner ON telegram_sessions(owner_yubikey_id);
CREATE INDEX idx_telegram_sessions_status ON telegram_sessions(session_status);
CREATE INDEX idx_telegram_sessions_locked ON telegram_sessions(is_locked);
CREATE INDEX idx_telegram_sessions_last_accessed ON telegram_sessions(last_accessed);
CREATE INDEX idx_telegram_sessions_phone ON telegram_sessions(telegram_phone);
CREATE INDEX idx_telegram_sessions_username ON telegram_sessions(telegram_username);

-- Session lock indexes
CREATE INDEX idx_session_locks_session_id ON session_locks(session_id);
CREATE INDEX idx_session_locks_yubikey ON session_locks(locked_by_yubikey);
CREATE INDEX idx_session_locks_status ON session_locks(lock_status);
CREATE INDEX idx_session_locks_expires ON session_locks(lock_expires);

-- Audit log indexes
CREATE INDEX idx_security_audit_yubikey ON security_audit_log(yubikey_identity);
CREATE INDEX idx_security_audit_timestamp ON security_audit_log(event_timestamp);
CREATE INDEX idx_security_audit_severity ON security_audit_log(event_severity);
CREATE INDEX idx_security_audit_type ON security_audit_log(event_type);

-- Access log indexes
CREATE INDEX idx_session_access_session ON session_access_log(session_id);
CREATE INDEX idx_session_access_yubikey ON session_access_log(accessed_by_yubikey);
CREATE INDEX idx_session_access_timestamp ON session_access_log(access_timestamp);
CREATE INDEX idx_session_access_result ON session_access_log(access_result);

-- Certificate indexes
CREATE INDEX idx_tls_certificates_yubikey ON tls_certificates(yubikey_identity);
CREATE INDEX idx_tls_certificates_serial ON tls_certificates(certificate_serial);
CREATE INDEX idx_tls_certificates_expires ON tls_certificates(valid_until);

-- Performance monitoring indexes
CREATE INDEX idx_performance_metrics_type ON performance_metrics(metric_type);
CREATE INDEX idx_performance_metrics_timestamp ON performance_metrics(measurement_timestamp);
CREATE INDEX idx_system_health_component ON system_health(component_name);
CREATE INDEX idx_system_health_status ON system_health(health_status);

-- ============================================================================
-- FUNCTIONS AND TRIGGERS
-- ============================================================================

-- Function to update timestamps automatically
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_timestamp = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for automatic timestamp updates
CREATE TRIGGER trigger_yubikey_identities_updated
    BEFORE UPDATE ON yubikey_identities
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER trigger_yubikey_devices_updated
    BEFORE UPDATE ON yubikey_devices
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER trigger_telegram_sessions_updated
    BEFORE UPDATE ON telegram_sessions
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();

-- Function to automatically release expired locks
CREATE OR REPLACE FUNCTION release_expired_locks()
RETURNS INTEGER AS $$
DECLARE
    released_count INTEGER;
BEGIN
    UPDATE session_locks
    SET
        lock_status = 'expired',
        released_timestamp = NOW(),
        release_reason = 'Automatic expiry'
    WHERE
        lock_status = 'active'
        AND lock_expires < NOW()
        AND auto_release = true;

    GET DIAGNOSTICS released_count = ROW_COUNT;

    RETURN released_count;
END;
$$ LANGUAGE plpgsql;

-- Function to clean up old audit logs
CREATE OR REPLACE FUNCTION cleanup_audit_logs(retention_days INTEGER DEFAULT 365)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM security_audit_log
    WHERE event_timestamp < NOW() - INTERVAL '%s days' % retention_days;

    GET DIAGNOSTICS deleted_count = ROW_COUNT;

    DELETE FROM session_access_log
    WHERE access_timestamp < NOW() - INTERVAL '%s days' % retention_days;

    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- SECURITY POLICIES AND PERMISSIONS
-- ============================================================================

-- Create application user with limited permissions
-- Note: This should be run by a superuser
/*
CREATE USER tsm_secure_user WITH PASSWORD 'secure_generated_password';

-- Grant necessary permissions
GRANT CONNECT ON DATABASE tsm_secure_sessions TO tsm_secure_user;
GRANT USAGE ON SCHEMA public TO tsm_secure_user;

-- Table permissions
GRANT SELECT, INSERT, UPDATE ON yubikey_identities TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE ON yubikey_devices TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON telegram_sessions TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON session_locks TO tsm_secure_user;
GRANT INSERT ON session_access_log TO tsm_secure_user;
GRANT INSERT ON security_audit_log TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE ON tls_certificates TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON backup_metadata TO tsm_secure_user;
GRANT SELECT, INSERT, UPDATE ON sync_operations TO tsm_secure_user;
GRANT INSERT ON performance_metrics TO tsm_secure_user;
GRANT SELECT, INSERT ON system_health TO tsm_secure_user;

-- Sequence permissions
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO tsm_secure_user;

-- Function permissions
GRANT EXECUTE ON FUNCTION release_expired_locks() TO tsm_secure_user;
GRANT EXECUTE ON FUNCTION cleanup_audit_logs(INTEGER) TO tsm_secure_user;
*/

-- ============================================================================
-- INITIAL CONFIGURATION DATA
-- ============================================================================

-- Insert default system health checks
INSERT INTO system_health (component_name, health_status, health_score, check_results, next_check_due) VALUES
('database', 'healthy', 100, '{"connection_pool": "healthy", "query_performance": "optimal"}', NOW() + INTERVAL '5 minutes'),
('tls_certificates', 'healthy', 100, '{"certificate_expiry": "OK", "ca_status": "valid"}', NOW() + INTERVAL '1 hour'),
('yubikey_auth', 'healthy', 100, '{"auth_service": "online", "device_detection": "working"}', NOW() + INTERVAL '1 minute');

-- Schema version tracking
CREATE TABLE schema_version (
    version VARCHAR(20) PRIMARY KEY,
    applied_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    description TEXT
);

INSERT INTO schema_version (version, description) VALUES
('1.0.0', 'Initial TSM secure database schema with YubiKey authentication and encrypted session storage');

-- ============================================================================
-- COMMENTS FOR DOCUMENTATION
-- ============================================================================

COMMENT ON DATABASE tsm_secure_sessions IS 'TSM Secure Telegram Session Manager Database - Production v1.0.0';

COMMENT ON TABLE yubikey_identities IS 'Primary YubiKey authentication identities';
COMMENT ON TABLE yubikey_devices IS 'YubiKey devices associated with identities (multiple devices per identity)';
COMMENT ON TABLE telegram_sessions IS 'Encrypted Telegram session storage with metadata';
COMMENT ON TABLE session_locks IS 'Multi-user session locking coordination';
COMMENT ON TABLE session_access_log IS 'Detailed access logging for security audit';
COMMENT ON TABLE security_audit_log IS 'Security events and audit trail';
COMMENT ON TABLE tls_certificates IS 'TLS certificate management and rotation';
COMMENT ON TABLE backup_metadata IS 'Backup tracking and metadata';
COMMENT ON TABLE sync_operations IS 'Synchronization operation tracking';
COMMENT ON TABLE performance_metrics IS 'Database and application performance metrics';
COMMENT ON TABLE system_health IS 'System health monitoring and alerts';

-- End of schema
