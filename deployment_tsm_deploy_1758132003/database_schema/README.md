# TSM Secure Database Deployment

## Overview
This directory contains the complete PostgreSQL database schema and deployment scripts for TSM's secure session management system.

## Files
- `tsm_secure_schema.sql`: Complete PostgreSQL schema with security features
- `setup_database.sh`: Automated database setup script
- `database_config.json`: Database configuration parameters
- `connection_examples.py`: Python connection examples

## Features
- YubiKey identity management
- Encrypted session storage (AES-256-GCM)
- Session locking and access control
- Comprehensive audit logging
- TLS certificate management
- Backup and synchronization tracking
- Performance monitoring

## Deployment
1. Configure PostgreSQL server
2. Set TSM_DB_PASSWORD environment variable
3. Run: `./setup_database.sh`
4. Verify deployment with connection examples

## Security
- TLS 1.3 required for all connections
- Client certificate authentication
- Encrypted data at rest
- Full audit trail
