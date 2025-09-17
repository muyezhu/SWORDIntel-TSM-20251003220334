#!/bin/bash
# TSM Localhost Web Panel Startup Script

echo "🌐 Starting TSM Localhost Web Panel..."

# Check TLS certificates
if [ ! -f "web_panel_cert.pem" ] || [ ! -f "web_panel_key.pem" ]; then
    echo "🔐 Generating SSL certificates for web panel..."
    python3 -c "
from tsm_localhost_web_panel import TSMLocalhostWebPanel
panel = TSMLocalhostWebPanel()
panel.create_ssl_context()
"
fi

# Start web panel
echo "🚀 Starting localhost web panel on https://127.0.0.1:8443"
python3 tsm_localhost_web_panel.py
