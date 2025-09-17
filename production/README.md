# TSM Localhost-Only Web Panel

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
