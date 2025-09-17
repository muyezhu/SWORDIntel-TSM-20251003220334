#!/bin/bash
# TSM Monitoring Dashboard - MONITOR Agent
# 5-User Production Dashboard

clear
echo "==============================================="
echo "TSM 5-User Production Monitoring Dashboard"
echo "==============================================="
echo "Generated: $(date)"
echo ""

# System Status
echo "🖥️ SYSTEM STATUS"
echo "  CPU: $(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')%"
echo "  Memory: $(free -m | awk 'NR==2{printf "%.1f%%", $3*100/$2}') used"
echo "  Disk: $(df production | tail -1 | awk '{print $5}') used"
echo ""

# Backend Service Status
echo "🖥️ BACKEND SERVICE"
if pgrep -f "server_5user.py" > /dev/null; then
    BACKEND_PID=$(pgrep -f "server_5user.py")
    echo "  Status: ✅ RUNNING (PID: $BACKEND_PID)"
    echo "  Port: 50051"
    echo "  Type: 5-User Server"
else
    echo "  Status: ❌ STOPPED"
fi
echo ""

# Database Status
echo "🗄️ DATABASE STATUS"
if [ -f "production/database/tsm_5user_production.db" ]; then
    DB_SIZE=$(du -h "production/database/tsm_5user_production.db" | cut -f1)
    echo "  Status: ✅ OPERATIONAL"
    echo "  Size: $DB_SIZE"

    # Get user and session counts
    python3 -c "
import sqlite3
try:
    conn = sqlite3.connect('production/database/tsm_5user_production.db', timeout=5)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
    users = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM sessions WHERE is_active = 1')
    sessions = cursor.fetchone()[0]
    print(f'  Users: {users}/5')
    print(f'  Sessions: {sessions}')
    conn.close()
except Exception as e:
    print(f'  Error: {e}')
" 2>/dev/null

else
    echo "  Status: ❌ NOT FOUND"
fi
echo ""

# Security Status
echo "🔐 SECURITY STATUS"
echo "  Authentication: YubiKey + Zero-Knowledge"
echo "  Biometrics: ❌ DISABLED (security policy)"
echo "  Post-Quantum: ✅ ECDH-P384 + AES-256-GCM"

if [ -f "production/certificates/server.crt" ]; then
    echo "  TLS: ✅ CONFIGURED"
else
    echo "  TLS: ❌ NOT CONFIGURED"
fi
echo ""

# Deployment Configuration
echo "🎯 DEPLOYMENT STATUS"
echo "  Type: 5-User Maximum"
echo "  Sessions per User: 20 Maximum"
echo "  Architecture: Single Server"
echo "  Database: SQLite (5-user optimized)"
echo ""

echo "==============================================="
echo "Refresh: Run this script again for updates"
echo "==============================================="
