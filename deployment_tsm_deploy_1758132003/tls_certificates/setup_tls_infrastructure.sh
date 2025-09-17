#!/bin/bash
# TSM TLS Certificate Infrastructure Setup

set -e

echo "🔐 Setting up TLS certificate infrastructure..."

# Create certificate directories
mkdir -p tls_certs
mkdir -p tls_certs/ca
mkdir -p tls_certs/clients
mkdir -p tls_certs/servers

# Generate CA certificate
echo "📋 Generating Certificate Authority..."
openssl genrsa -out tls_certs/ca/tsm_ca.key 4096
openssl req -new -x509 -days 3650 -key tls_certs/ca/tsm_ca.key -out tls_certs/ca/tsm_ca.crt \
    -subj "/C=US/ST=State/L=City/O=TSM Security/OU=Certificate Authority/CN=TSM CA"

# Set secure permissions
chmod 600 tls_certs/ca/tsm_ca.key
chmod 644 tls_certs/ca/tsm_ca.crt

echo "✅ TLS certificate infrastructure setup completed"
echo "🔒 CA certificate: tls_certs/ca/tsm_ca.crt"
echo "🔑 CA private key: tls_certs/ca/tsm_ca.key (secure permissions)"
