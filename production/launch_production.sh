#!/bin/bash
# TSM Production Launch - OVERSIGHT Agent
# 5-User Production Deployment Launch

PRODUCTION_DIR="production"

echo "🚀 TSM 5-User Production Launch"
echo "=================================="
echo "Generated: $(date)"
echo ""

# Pre-launch validation
echo "🔍 Pre-launch validation..."

if [ ! -f "$PRODUCTION_DIR/backend/server_5user.py" ]; then
    echo "❌ Backend server not found"
    exit 1
fi

if [ ! -f "$PRODUCTION_DIR/database/tsm_5user_production.db" ]; then
    echo "❌ Production database not found"
    exit 1
fi

echo "✅ Pre-launch validation passed"
echo ""

# Start production services
echo "🚀 Starting production services..."

cd "$PRODUCTION_DIR"

# Start backend server
echo "🖥️ Starting TSM backend server..."
./start_backend_service.sh &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# Wait for server startup
sleep 5

# Start monitoring
echo "📊 Starting monitoring system..."
./monitoring_dashboard.sh &
MONITOR_PID=$!

# Start backup system
echo "💾 Starting backup system..."
./automated_backup.sh &
BACKUP_PID=$!

echo ""
echo "✅ TSM 5-User Production System LAUNCHED!"
echo "=================================="
echo "Backend Server: PID $BACKEND_PID"
echo "Monitoring: PID $MONITOR_PID"
echo "Backup System: PID $BACKUP_PID"
echo ""
echo "📱 Android App: production_apk/tsm-5user-production-v1.0.0.apk"
echo "🔐 Security: YubiKey + Zero-Knowledge authentication"
echo "👥 Users: 5 maximum (20 sessions each)"
echo "🗄️ Database: SQLite (5-user optimized)"
echo ""
echo "🎯 Production deployment complete!"
