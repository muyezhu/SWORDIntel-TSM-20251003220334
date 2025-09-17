#!/bin/bash
# TSM Monitoring Script
# INFRASTRUCTURE Agent - Production Monitoring

echo "📊 Starting TSM 5-User Monitoring..."

# Check backend server health
if curl -f http://localhost:50051/health 2>/dev/null; then
    echo "✅ Backend server healthy"
else
    echo "❌ Backend server not responding"
fi

# Check database
if [ -f "./database/tsm_5user_production.db" ]; then
    DB_SIZE=$(du -h "./database/tsm_5user_production.db" | cut -f1)
    echo "✅ Database healthy: $DB_SIZE"
else
    echo "❌ Database not found"
fi

# Check system resources
echo "📊 System Resources:"
echo "  Memory: $(free -h | grep Mem | awk '{print $3 "/" $2}')"
echo "  Disk: $(df -h . | tail -1 | awk '{print $3 "/" $2 " (" $5 " used)"}')"
echo "  Load: $(uptime | awk -F'load average:' '{print $2}')"
