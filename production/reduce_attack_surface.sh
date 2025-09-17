#!/bin/bash
# TSM Attack Surface Reduction - SECURITY Agent
# Production security hardening

echo "🛡️ TSM Attack Surface Reduction - Security Hardening"

# 1. Remove unnecessary files and services
echo "🧹 Removing unnecessary files..."

# Remove test and development files from production
find production -name "*test*" -not -path "*/logs/*" -delete 2>/dev/null || true
find production -name "*debug*" -not -path "*/logs/*" -delete 2>/dev/null || true
find production -name "*.pyc" -delete 2>/dev/null || true
find production -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

# 2. Secure file permissions
echo "🔐 Hardening file permissions..."

# Database files - restrict access
chmod 600 production/database/*.db 2>/dev/null || true

# Certificate private keys - maximum security
chmod 600 production/certificates/*.key 2>/dev/null || true

# Configuration files - group readable only
chmod 640 production/*.json 2>/dev/null || true

# Executable scripts - owner only
chmod 700 production/*.sh 2>/dev/null || true

# 3. Network security hardening
echo "🌐 Network security hardening..."

# Only allow required port (50051)
if command -v ufw >/dev/null 2>&1; then
    ufw --force reset
    ufw default deny incoming
    ufw default allow outgoing
    ufw allow 50051/tcp comment "TSM gRPC Server"
    ufw --force enable
    echo "✅ Firewall configured: Only port 50051 allowed"
else
    echo "⚠️ UFW not available - manual firewall configuration required"
fi

# 4. Disable unnecessary system services
echo "🚫 Disabling unnecessary services..."

# List of services to disable for security (if running)
SERVICES_TO_DISABLE="telnet ftp rsh rlogin finger"

for service in $SERVICES_TO_DISABLE; do
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        systemctl stop "$service" 2>/dev/null || true
        systemctl disable "$service" 2>/dev/null || true
        echo "🚫 Disabled service: $service"
    fi
done

# 5. Secure system configuration
echo "⚙️ Hardening system configuration..."

# Set secure umask
echo "umask 027" >> production/.profile

# Disable core dumps for security
echo "* hard core 0" >> production/limits.conf

echo "✅ Attack surface reduction complete"
echo "🛡️ Production security hardening applied"
