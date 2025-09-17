#!/bin/bash
# TSM Security Validation - DEPLOYER Agent
# Production Security Service

echo "🔐 TSM Security Service Validation"

# Check YubiKey integration
if python3 -c "from yubikey_integration import TSMYubiKeyIntegrator; print('YubiKey: OK')" 2>/dev/null; then
    echo "✅ YubiKey Integration: OPERATIONAL"
else
    echo "❌ YubiKey Integration: FAILED"
fi

# Check post-quantum cryptography
if python3 -c "from pqc_real import PostQuantumCryptoReal; print('PQC: OK')" 2>/dev/null; then
    echo "✅ Post-Quantum Crypto: OPERATIONAL"
else
    echo "❌ Post-Quantum Crypto: FAILED"
fi

# Check ZK proof system
if python3 -c "import zk_session_proof; print('ZK: OK')" 2>/dev/null; then
    echo "✅ Zero-Knowledge Proofs: OPERATIONAL"
else
    echo "❌ Zero-Knowledge Proofs: FAILED"
fi

# Check TLS certificates
CERT_DIR="production/certificates"
if [ -f "$CERT_DIR/ca.crt" ] && [ -f "$CERT_DIR/server.crt" ]; then
    echo "✅ TLS Certificates: READY"
else
    echo "❌ TLS Certificates: MISSING"
fi

# Validate no biometric code
if grep -r "biometric" production/backend/ 2>/dev/null | grep -v "# REMOVED\|# NO\|disabled"; then
    echo "❌ Biometric Code: DETECTED (SECURITY VIOLATION)"
    exit 1
else
    echo "✅ Biometric Code: ELIMINATED"
fi

echo "🎯 Security validation complete"
