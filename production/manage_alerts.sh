#!/bin/bash
# TSM Alert Manager - MONITOR Agent
# 5-User Production Alert Management

ALERT_LOG="production/logs/alerts.log"
mkdir -p "$(dirname "$ALERT_LOG")"

case "$1" in
    check)
        echo "🚨 Checking system alerts..."

        # Check system alerts
        if [ -f "production/logs/system_monitor.log" ]; then
            RECENT_ALERTS=$(tail -n 50 "production/logs/system_monitor.log" | grep "ALERT" | wc -l)
            echo "System alerts (last 50 entries): $RECENT_ALERTS"
        fi

        # Check security alerts
        if [ -f "production/logs/security_monitor.log" ]; then
            SECURITY_ALERTS=$(tail -n 50 "production/logs/security_monitor.log" | grep "ALERT\|CRITICAL" | wc -l)
            echo "Security alerts (last 50 entries): $SECURITY_ALERTS"
        fi

        # Check database alerts
        if [ -f "production/logs/database_monitor.log" ]; then
            DATABASE_ALERTS=$(tail -n 50 "production/logs/database_monitor.log" | grep "ALERT\|ERROR" | wc -l)
            echo "Database alerts (last 50 entries): $DATABASE_ALERTS"
        fi
        ;;

    summary)
        echo "📊 Alert Summary for TSM 5-User Deployment"
        echo "Generated: $(date)"
        echo ""

        # System health summary
        echo "🖥️ System Health:"
        echo "  CPU Alert Threshold: 80.0%"
        echo "  Memory Alert Threshold: 75.0%"
        echo "  Disk Alert Threshold: 85.0%"
        echo ""

        # Security health summary
        echo "🔐 Security Health:"
        echo "  Authentication: YubiKey + ZK proofs required"
        echo "  Biometrics: DISABLED (zero tolerance)"
        echo "  TLS: Certificate monitoring enabled"
        echo ""

        # 5-User deployment limits
        echo "👥 5-User Deployment Limits:"
        echo "  Maximum Users: 5"
        echo "  Sessions per User: 20"
        echo "  Alert on limit violations: ENABLED"
        ;;

    *)
        echo "Usage: $0 {check|summary}"
        exit 1
        ;;
esac
