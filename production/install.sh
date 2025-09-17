#!/bin/bash
# TSM Localhost-Only Web Panel Installation Script

set -e

echo "📦 Installing TSM Localhost-Only Web Panel..."
echo "=" * 60

# Install dependencies
echo "📋 Installing Python dependencies..."
pip3 install flask cryptography

# Install systemd service (if user has sudo)
if command -v sudo >/dev/null 2>&1; then
    echo "🔧 Installing systemd service..."
    sudo cp tsm-web-panel.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable tsm-web-panel
    echo "  ✅ Service installed and enabled"

    echo ""
    echo "🎯 Installation Complete!"
    echo "  Start: sudo systemctl start tsm-web-panel"
    echo "  Status: sudo systemctl status tsm-web-panel"
    echo "  Logs: journalctl -u tsm-web-panel -f"
else
    echo "⚠️  No sudo access - service not installed"
    echo "  Run manually: ./start_web_panel.sh"
fi

echo ""
echo "🌐 Access: https://127.0.0.1:8443"
echo "🔑 Authentication: YubiKey-only (no usernames)"
echo "🔒 Security: Localhost-only access enforced"
echo "📱 Features: 500-session Telegram management"
