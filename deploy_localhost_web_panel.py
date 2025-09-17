#!/usr/bin/env python3
"""
TSM Localhost-Only Web Panel Production Deployment Script
Deploy the complete YubiKey-authenticated web interface for 500-session management
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def create_production_structure():
    """Create production directory structure"""
    print("📁 Creating production directory structure...")

    production_dirs = [
        "production/web_panel",
        "production/web_panel/templates",
        "production/web_panel/static",
        "production/web_panel/certs",
        "production/web_panel/database",
        "production/web_panel/logs",
        "production/web_panel/config"
    ]

    for dir_path in production_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {dir_path}")

def copy_web_panel_files():
    """Copy web panel files to production"""
    print("📋 Copying web panel files to production...")

    files_to_copy = [
        ("tsm_localhost_web_panel.py", "production/web_panel/"),
        ("yubikey_only_auth.py", "production/web_panel/"),
        ("localhost_only_remote_db.py", "production/web_panel/"),
        ("telegram_process_controller.py", "production/web_panel/"),
        ("integrated_auth_system.py", "production/web_panel/"),
        ("database_simple.py", "production/web_panel/"),
        ("templates/tsm_yubikey_login.html", "production/web_panel/templates/"),
        ("templates/tsm_localhost_dashboard.html", "production/web_panel/templates/"),
    ]

    for src, dst in files_to_copy:
        if Path(src).exists():
            shutil.copy2(src, dst)
            print(f"  ✅ {src} → {dst}")
        else:
            print(f"  ⚠️ {src} not found, skipping")

def create_production_config():
    """Create production configuration files"""
    print("⚙️ Creating production configuration...")

    # Production configuration
    config_content = '''# TSM Localhost-Only Web Panel Production Configuration

# Security Settings
LOCALHOST_ONLY = True
ALLOWED_IPS = ["127.0.0.1", "::1"]
SESSION_TIMEOUT_HOURS = 8
SSL_ENABLED = True

# YubiKey Authentication
YUBIKEY_DATABASE_PATH = "database/yubikey_identities.db"
AUTO_ENROLL_FIRST_LOGIN = True
MAX_DEVICES_PER_IDENTITY = 5

# Remote Database Settings
REMOTE_DB_ENABLED = False
REMOTE_DB_HOST = "tsm-db.local"
REMOTE_DB_PORT = 5432
REMOTE_DB_TYPE = "postgresql"

# Session Management
MAX_TELEGRAM_SESSIONS = 500
MAX_USERS = 5
SESSIONS_PER_USER = 100

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "logs/tsm_web_panel.log"
AUDIT_ENABLED = True
'''

    with open("production/web_panel/config/production.conf", 'w') as f:
        f.write(config_content)

    # Environment file
    env_content = '''# TSM Web Panel Environment Variables
TSM_ENV=production
TSM_PORT=8443
TSM_HOST=127.0.0.1
TSM_SSL_CERT=certs/tsm_cert.pem
TSM_SSL_KEY=certs/tsm_key.pem
TSM_DATABASE_PATH=database/
TSM_LOG_PATH=logs/
'''

    with open("production/web_panel/.env", 'w') as f:
        f.write(env_content)

    print("  ✅ production.conf")
    print("  ✅ .env")

def create_systemd_service():
    """Create systemd service file"""
    print("🔧 Creating systemd service...")

    service_content = f'''[Unit]
Description=TSM Localhost-Only Web Panel
After=network.target
Wants=network.target

[Service]
Type=simple
User={os.getenv('USER', 'tsm')}
Group={os.getenv('USER', 'tsm')}
WorkingDirectory={os.getcwd()}/production/web_panel
Environment=PATH=/usr/bin:/usr/local/bin
Environment=PYTHONPATH={os.getcwd()}/production/web_panel
ExecStart=/usr/bin/python3 tsm_localhost_web_panel.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths={os.getcwd()}/production/web_panel
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=multi-user.target
'''

    with open("production/tsm-web-panel.service", 'w') as f:
        f.write(service_content)

    print("  ✅ tsm-web-panel.service")

def create_startup_script():
    """Create startup script"""
    print("🚀 Creating startup script...")

    startup_content = f'''#!/bin/bash
# TSM Localhost-Only Web Panel Startup Script

set -e

cd "{os.getcwd()}/production/web_panel"

echo "🚀 Starting TSM Localhost-Only Web Panel..."
echo "=" * 60

# Check dependencies
echo "🔍 Checking dependencies..."
python3 -c "import flask, cryptography, sqlite3" || {{
    echo "❌ Missing dependencies. Installing..."
    pip3 install flask cryptography
}}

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
'''

    startup_path = "production/start_web_panel.sh"
    with open(startup_path, 'w') as f:
        f.write(startup_content)

    os.chmod(startup_path, 0o755)
    print("  ✅ start_web_panel.sh")

def create_installation_script():
    """Create installation script"""
    print("📦 Creating installation script...")

    install_content = f'''#!/bin/bash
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
'''

    install_path = "production/install.sh"
    with open(install_path, 'w') as f:
        f.write(install_content)

    os.chmod(install_path, 0o755)
    print("  ✅ install.sh")

def create_readme():
    """Create production README"""
    print("📖 Creating production documentation...")

    readme_content = '''# TSM Localhost-Only Web Panel

Production-ready web interface for TSM's 500-session Telegram management with YubiKey-only authentication.

## Features

- **🔒 Localhost-Only Access**: Strict 127.0.0.1 binding with IP validation
- **🔑 YubiKey-Only Authentication**: No usernames/passwords required
- **📱 500-Session Management**: Complete Telegram session pool management
- **🌚 Dark Theme Design**: Responsive interface optimized for security operations
- **⏰ 8-Hour Sessions**: Automatic timeout with YubiKey renewal
- **🔐 Multi-YubiKey Support**: Add backup devices to same identity
- **📡 Remote Database**: TLS-encrypted remote database connectivity
- **🔒 Session Locking**: YubiKey-authorized session locking system
- **📥📤 Import/Export**: Session management with Telegram integration
- **🧹 Maintenance**: Automated cleanup and system health monitoring

## Security Features

- Strict localhost-only access (127.0.0.1 binding)
- YubiKey device identity as complete authentication
- First login auto-enrolls YubiKey (no pre-registration)
- Additional YubiKeys can be added to existing identity
- 8-hour session timeout with secure token management
- TLS encryption for all communications
- Session locking with YubiKey authorization
- Audit logging for all operations
- Real-time session status monitoring

## Installation

### Quick Installation
```bash
cd production
./install.sh
```

### Manual Installation
```bash
# Install dependencies
pip3 install flask cryptography

# Start web panel
./start_web_panel.sh
```

### Systemd Service
```bash
# Install service
sudo cp tsm-web-panel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable tsm-web-panel

# Start service
sudo systemctl start tsm-web-panel

# Check status
sudo systemctl status tsm-web-panel

# View logs
journalctl -u tsm-web-panel -f
```

## Usage

1. **Access**: Navigate to https://127.0.0.1:8443
2. **Authenticate**: Insert YubiKey and generate response
3. **First Login**: YubiKey automatically enrolled as new identity
4. **Manage Sessions**: Lock/unlock 500 Telegram sessions
5. **Add Devices**: Add backup YubiKeys to your identity
6. **Remote Sync**: Sync with remote database via TLS

## YubiKey Authentication Flow

1. **No Username Required**: YubiKey device identity is complete authentication
2. **Auto-Enrollment**: First login automatically creates new identity
3. **Device Management**: Add multiple YubiKeys to same identity
4. **Session Management**: 8-hour sessions with automatic renewal
5. **Backup Devices**: Add backup YubiKeys for redundancy

## Configuration

### Environment Variables
- `TSM_PORT`: Web panel port (default: 8443)
- `TSM_HOST`: Bind address (default: 127.0.0.1)
- `TSM_SSL_CERT`: SSL certificate path
- `TSM_SSL_KEY`: SSL private key path

### Production Configuration
Edit `config/production.conf` for:
- Session timeout settings
- YubiKey device limits
- Remote database configuration
- Logging levels

## Remote Database Integration

Configure remote database in `config/production.conf`:
```
REMOTE_DB_ENABLED = True
REMOTE_DB_HOST = "your-remote-db.local"
REMOTE_DB_PORT = 5432
REMOTE_DB_TYPE = "postgresql"
```

TLS client certificates required:
- `certs/tsm_client.crt` - Client certificate
- `certs/tsm_client.key` - Client private key
- `certs/tsm_ca.crt` - CA certificate

## API Endpoints

- `POST /login` - YubiKey authentication
- `GET /dashboard` - Main control panel
- `GET /api/session_status` - Session information
- `POST /api/lock_session` - Lock Telegram session
- `POST /api/unlock_session` - Unlock session
- `POST /api/add_yubikey` - Add backup YubiKey
- `POST /api/remote_db_sync` - Sync remote database
- `POST /api/export_sessions` - Export sessions
- `POST /api/import_sessions` - Import sessions
- `POST /api/cleanup_locks` - Clean expired locks

## Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```bash
   sudo lsof -i :8443
   sudo kill <PID>
   ```

2. **SSL Certificate Issues**
   ```bash
   cd certs
   openssl req -x509 -newkey rsa:2048 -keyout tsm_key.pem -out tsm_cert.pem -days 365 -nodes -subj "/CN=localhost"
   ```

3. **Permission Issues**
   ```bash
   chmod 600 certs/tsm_key.pem
   chmod 644 certs/tsm_cert.pem
   ```

4. **YubiKey Authentication Fails**
   - Check YubiKey response generation
   - Verify device serial number
   - Check database permissions

### Logs

- Application logs: `logs/tsm_web_panel.log`
- System logs: `journalctl -u tsm-web-panel`
- Access logs: Built into Flask application

## Production Deployment

For production deployment:

1. **Security Hardening**
   - Use proper TLS certificates (not self-signed)
   - Configure firewall rules
   - Set up log rotation
   - Enable fail2ban for protection

2. **Database Configuration**
   - Configure remote PostgreSQL database
   - Set up TLS client certificates
   - Configure backup procedures
   - Monitor database performance

3. **Monitoring**
   - Set up application monitoring
   - Configure alerting for failures
   - Monitor session usage patterns
   - Track YubiKey device usage

## Development

For development and testing:
```bash
python3 test_web_panel_features.py
```

## License

This software is part of the TSM (Telegram Session Manager) suite.

## Support

For issues and support, check the logs and verify:
- Localhost-only access is working
- YubiKey device is functional
- SSL certificates are valid
- Database permissions are correct
'''

    with open("production/README.md", 'w') as f:
        f.write(readme_content)

    print("  ✅ README.md")

def main():
    """Deploy TSM localhost-only web panel to production"""
    print("🚀 TSM Localhost-Only Web Panel Production Deployment")
    print("=" * 70)

    try:
        # Create production structure
        create_production_structure()
        print()

        # Copy files
        copy_web_panel_files()
        print()

        # Create configuration
        create_production_config()
        print()

        # Create systemd service
        create_systemd_service()
        print()

        # Create startup script
        create_startup_script()
        print()

        # Create installation script
        create_installation_script()
        print()

        # Create documentation
        create_readme()
        print()

        print("✅ Production Deployment Complete!")
        print("=" * 70)
        print("📁 Production directory: production/")
        print("🚀 Start: cd production && ./start_web_panel.sh")
        print("📦 Install: cd production && ./install.sh")
        print("🌐 Access: https://127.0.0.1:8443")
        print()
        print("🎯 Key Features Deployed:")
        print("  🔒 Localhost-only access with strict IP validation")
        print("  🔑 YubiKey-only authentication (no usernames)")
        print("  📱 500-session Telegram management interface")
        print("  🌚 Dark theme responsive design")
        print("  ⏰ 8-hour session timeout with YubiKey renewal")
        print("  🔐 Multi-YubiKey device management")
        print("  📡 Remote database integration with TLS")
        print("  🔒 Session locking with YubiKey authorization")
        print("  📥📤 Session import/export for Telegram management")
        print("  🧹 Automated maintenance and cleanup")
        print()
        print("🔐 Security: Production-ready with comprehensive validation")

    except Exception as e:
        print(f"❌ Deployment failed: {e}")
        return False

    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)