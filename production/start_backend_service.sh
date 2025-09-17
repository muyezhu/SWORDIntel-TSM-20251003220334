#!/bin/bash
# TSM Backend Service Startup - DEPLOYER Agent
# 5-User Production Deployment

cd production/backend

export TSM_MAX_USERS=5
export TSM_MAX_SESSIONS_PER_USER=20
export TSM_DEPLOYMENT_TYPE=5-user
export TSM_PRODUCTION_MODE=true

echo "🖥️ Starting TSM 5-User Backend Service..."
echo "📊 Configuration: 5 users max, 20 sessions per user"

# Install dependencies if needed
if [ -f "requirements.txt" ]; then
    pip3 install -r requirements.txt --quiet
fi

# Start backend server
python3 server_5user.py &
BACKEND_PID=$!

echo "✅ Backend service started (PID: $BACKEND_PID)"
echo "🌐 Listening on port 50051"

# Save PID for monitoring
echo $BACKEND_PID > backend.pid

wait $BACKEND_PID
