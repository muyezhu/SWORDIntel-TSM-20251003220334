#!/bin/bash
# TSM TLS Configuration Script
# INFRASTRUCTURE Agent - TLS Deployment

CERT_DIR="./certificates"

echo "🔐 Configuring TLS for TSM 5-User Deployment..."

# Validate certificates
if [ ! -f "$CERT_DIR/ca.crt" ]; then
    echo "❌ CA certificate not found"
    exit 1
fi

if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    echo "❌ Server certificate or key not found"
    exit 1
fi

# Set secure permissions
chmod 644 "$CERT_DIR"/*.crt
chmod 600 "$CERT_DIR"/*.key

echo "✅ TLS certificates configured with secure permissions"
echo "📋 Certificate status:"
ls -la "$CERT_DIR"
