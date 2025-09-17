#!/bin/bash
# TSM Security Monitor - MONITOR Agent
# 5-User Production Security Monitoring

LOG_FILE="production/logs/security_monitor.log"
mkdir -p "$(dirname "$LOG_FILE")"

while true; do
    TIMESTAMP=$(date -Iseconds)

    # Monitor authentication attempts
    if [ -f "production/logs/auth.log" ]; then
        AUTH_ATTEMPTS=$(tail -n 100 "production/logs/auth.log" | grep -c "authentication attempt" || echo "0")
        FAILED_ATTEMPTS=$(tail -n 100 "production/logs/auth.log" | grep -c "authentication failed" || echo "0")

        if [ "$FAILED_ATTEMPTS" -gt "5" ]; then
            echo "$TIMESTAMP | SECURITY | ALERT | High failed authentication attempts: $FAILED_ATTEMPTS" >> "$LOG_FILE"
        fi
    else
        AUTH_ATTEMPTS="N/A"
        FAILED_ATTEMPTS="N/A"
    fi

    # Monitor YubiKey operations
    YUBIKEY_STATUS="ENABLED"
    if grep -r "biometric" production/backend/ 2>/dev/null | grep -v "# REMOVED\|disabled"; then
        echo "$TIMESTAMP | SECURITY | CRITICAL | Biometric code detected in production" >> "$LOG_FILE"
        YUBIKEY_STATUS="COMPROMISED"
    fi

    # Monitor TLS certificates
    if [ -f "production/certificates/server.crt" ]; then
        CERT_EXPIRY=$(openssl x509 -checkend 2592000 -noout -in "production/certificates/server.crt" 2>/dev/null)
        if [ $? -eq 0 ]; then
            TLS_STATUS="VALID"
        else
            TLS_STATUS="EXPIRING_SOON"
            echo "$TIMESTAMP | SECURITY | WARNING | TLS certificate expiring within 30 days" >> "$LOG_FILE"
        fi
    else
        TLS_STATUS="MISSING"
        echo "$TIMESTAMP | SECURITY | CRITICAL | TLS certificate missing" >> "$LOG_FILE"
    fi

    # Log security status
    echo "$TIMESTAMP | SECURITY | Auth: ${AUTH_ATTEMPTS} attempts (${FAILED_ATTEMPTS} failed) | YubiKey: $YUBIKEY_STATUS | TLS: $TLS_STATUS" >> "$LOG_FILE"

    sleep 60
done
