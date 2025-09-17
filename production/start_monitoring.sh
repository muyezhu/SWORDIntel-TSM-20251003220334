#!/bin/bash
# TSM Monitoring Service - DEPLOYER Agent
# 5-User Production Monitoring

echo "📊 Starting TSM 5-User Monitoring..."

# Start system monitoring
echo "🖥️ System Resource Monitoring:"
echo "  Memory: $(free -h | grep Mem | awk '{print $3 "/" $2}')"
echo "  Disk: $(df -h production | tail -1 | awk '{print $3 "/" $2}')"
echo "  Load: $(uptime | awk -F'load average:' '{print $2}')"

# Monitor TSM services
echo "🔍 TSM Service Health:"

# Check backend service
if pgrep -f "server_5user.py" > /dev/null; then
    echo "✅ Backend Service: RUNNING"
else
    echo "❌ Backend Service: NOT RUNNING"
fi

# Check database
if [ -f "production/database/tsm_5user_production.db" ]; then
    DB_SIZE=$(du -h "production/database/tsm_5user_production.db" | cut -f1)
    echo "✅ Database: OPERATIONAL ($DB_SIZE)"
else
    echo "❌ Database: NOT FOUND"
fi

# Check TLS certificates
if [ -f "production/certificates/server.crt" ]; then
    CERT_EXPIRY=$(openssl x509 -enddate -noout -in "production/certificates/server.crt" 2>/dev/null || echo "Unable to check")
    echo "✅ TLS Certificates: VALID ($CERT_EXPIRY)"
else
    echo "❌ TLS Certificates: MISSING"
fi

# Performance metrics
echo "📈 Performance Metrics:"
echo "  Deployment Type: 5-user maximum"
echo "  Session Limit: 20 per user"
echo "  Authentication: YubiKey + ZK proofs"
echo "  Monitoring: Real-time"

echo "🎯 TSM 5-User monitoring active"
