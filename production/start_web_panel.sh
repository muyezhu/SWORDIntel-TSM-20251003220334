#!/bin/bash
# TSM Localhost-Only Web Panel Startup Script

set -e

cd "/home/john/TSM/production/web_panel"

echo "🚀 Starting TSM Localhost-Only Web Panel..."
echo "=" * 60

# Check dependencies
echo "🔍 Checking dependencies..."
python3 -c "import flask, cryptography, sqlite3" || {
    echo "❌ Missing dependencies. Installing..."
    pip3 install flask cryptography
}

# Check SSL certificates
if [ ! -f "certs/tsm_cert.pem" ]; then
    echo "🔐 Generating SSL certificates..."
    mkdir -p certs
    openssl req -x509 -newkey rsa:2048 -keyout certs/tsm_key.pem -out certs/tsm_cert.pem -days 365 -nodes -subj "/CN=localhost"
    chmod 600 certs/tsm_key.pem
    chmod 644 certs/tsm_cert.pem
    echo "  ✅ SSL certificates generated"
fi

# Create database directory
mkdir -p database logs

# Check if running as service
if systemctl is-active --quiet tsm-web-panel 2>/dev/null; then
    echo "🔄 Restarting systemd service..."
    sudo systemctl restart tsm-web-panel
    echo "✅ Service restarted"
else
    echo "🌐 Starting in foreground mode..."
    python3 tsm_localhost_web_panel.py
fi
