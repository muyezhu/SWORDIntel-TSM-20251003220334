#!/bin/bash
# Network Security Monitoring Startup Script

echo "🛡️ Starting TSM Network Security Monitoring..."

# Create log directories
mkdir -p logs/network
mkdir -p logs/security
mkdir -p reports/monitoring

# Start network monitoring
python3 network_security_monitoring.py --daemon &
MONITOR_PID=$!

echo "Network Security Monitor PID: $MONITOR_PID" > network_monitor.pid
echo "✅ Network security monitoring started"
