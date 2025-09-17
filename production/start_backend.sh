#!/bin/bash
# TSM 5-User Backend Start Script
# INFRASTRUCTURE Agent - Backend Deployment

export TSM_MAX_USERS=5
export TSM_MAX_SESSIONS_PER_USER=20
export TSM_DEPLOYMENT_TYPE=5-user
export TSM_BIOMETRICS_DISABLED=true
export TSM_YUBIKEY_REQUIRED=true
export TSM_PRODUCTION_MODE=true

echo "🚀 Starting TSM 5-User Backend Server..."

# Validate environment
if [ ! -f "server_5user.py" ]; then
    echo "❌ Backend server not found"
    exit 1
fi

if [ ! -f "database/tsm_5user_production.db" ]; then
    echo "❌ Production database not found"
    exit 1
fi

# Install dependencies
pip3 install -r requirements.txt

# Start server
echo "✅ Starting server with 5-user configuration..."
python3 server_5user.py
