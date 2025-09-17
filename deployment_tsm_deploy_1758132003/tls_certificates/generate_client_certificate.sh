#!/bin/bash
# Generate TLS client certificate for YubiKey identity

if [ $# -ne 1 ]; then
    echo "Usage: $0 <yubikey_identity>"
    exit 1
fi

YUBIKEY_ID="$1"
echo "🔑 Generating client certificate for YubiKey: $YUBIKEY_ID"

# Generate client private key
openssl genrsa -out "tls_certs/clients/client_${YUBIKEY_ID}.key" 4096

# Generate certificate signing request
openssl req -new -key "tls_certs/clients/client_${YUBIKEY_ID}.key" \
    -out "tls_certs/clients/client_${YUBIKEY_ID}.csr" \
    -subj "/C=US/ST=State/L=City/O=TSM Security/OU=YubiKey Client/CN=tsm-client-${YUBIKEY_ID}"

# Sign with CA
openssl x509 -req -in "tls_certs/clients/client_${YUBIKEY_ID}.csr" \
    -CA tls_certs/ca/tsm_ca.crt -CAkey tls_certs/ca/tsm_ca.key \
    -CAcreateserial -out "tls_certs/clients/client_${YUBIKEY_ID}.crt" \
    -days 90 -extensions v3_req

# Set permissions
chmod 600 "tls_certs/clients/client_${YUBIKEY_ID}.key"
chmod 644 "tls_certs/clients/client_${YUBIKEY_ID}.crt"

# Clean up CSR
rm "tls_certs/clients/client_${YUBIKEY_ID}.csr"

echo "✅ Client certificate generated for $YUBIKEY_ID"
echo "🔒 Certificate: tls_certs/clients/client_${YUBIKEY_ID}.crt"
echo "🔑 Private key: tls_certs/clients/client_${YUBIKEY_ID}.key"
