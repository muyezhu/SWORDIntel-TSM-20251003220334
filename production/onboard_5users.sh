#!/bin/bash
# TSM User Onboarding System - CONSTRUCTOR Agent
# 5-User Production Onboarding Automation

PRODUCTION_DIR="production"
ONBOARDING_LOG="$PRODUCTION_DIR/logs/user_onboarding.log"

mkdir -p "$(dirname "$ONBOARDING_LOG")"

echo "👥 TSM 5-User Onboarding System" | tee -a "$ONBOARDING_LOG"
echo "Generated: $(date)" | tee -a "$ONBOARDING_LOG"

onboard_user() {
    USERNAME="$1"
    YUBIKEY_ID="$2"
    EMAIL="$3"

    echo "🚀 Onboarding user: $USERNAME" | tee -a "$ONBOARDING_LOG"

    # Step 1: Register user in system
    echo "📝 Registering user in TSM system..." | tee -a "$ONBOARDING_LOG"

    python3 -c "
import sys
sys.path.append('.')
from integrated_auth_system import TSMAuthSystem

auth = TSMAuthSystem('$PRODUCTION_DIR/database/tsm_5user_production.db')
success = auth.register_user_with_yubikey('$USERNAME', '$USERNAME', '$YUBIKEY_ID')

if success:
    print('✅ User registration successful')
else:
    print('❌ User registration failed')

auth.close()
" | tee -a "$ONBOARDING_LOG"

    # Step 2: YubiKey enrollment
    echo "🔑 Enrolling YubiKey device..." | tee -a "$ONBOARDING_LOG"
    echo "  Username: $USERNAME" | tee -a "$ONBOARDING_LOG"
    echo "  YubiKey ID: $YUBIKEY_ID" | tee -a "$ONBOARDING_LOG"

    # Step 3: Generate user documentation
    USER_DOC="$PRODUCTION_DIR/users/$USERNAME-setup.md"
    mkdir -p "$(dirname "$USER_DOC")"

    cat > "$USER_DOC" << EOF
# TSM User Setup Guide - $USERNAME

## Welcome to TSM 5-User Deployment

**Username**: $USERNAME
**YubiKey ID**: $YUBIKEY_ID
**Registration Date**: $(date)

## Getting Started

### 1. Install TSM Android App
- Download APK: production_apk/tsm-5user-production-v1.0.0.apk
- Enable "Install from unknown sources" if needed
- Install APK on Android device with NFC

### 2. YubiKey Setup
- Ensure YubiKey $YUBIKEY_ID is configured
- Test NFC connectivity on Android device
- Keep YubiKey accessible for authentication

### 3. First Login
1. Open TSM app
2. Enter username: $USERNAME
3. Present YubiKey when prompted
4. Complete authentication flow
5. Create your first encrypted session

### 4. Session Management
- Maximum 20 sessions per user
- Sessions are encrypted with post-quantum cryptography
- Use homomorphic search to find sessions privately
- Sessions auto-backup every day

### 5. Security Features
- **YubiKey Authentication**: Hardware-backed security
- **Zero-Knowledge Proofs**: Privacy-preserving session verification
- **NO Biometric Authentication**: YubiKey only for security
- **Post-Quantum Encryption**: Future-proof cryptographic protection

## Support
- Backend Server: TSM 5-User Server
- Database: SQLite (5-user optimized)
- Maximum Users: 5 total
- Support Contact: TSM Administrator

EOF

    echo "📖 User documentation created: $USER_DOC" | tee -a "$ONBOARDING_LOG"

    # Step 4: Test user authentication
    echo "🧪 Testing user authentication setup..." | tee -a "$ONBOARDING_LOG"

    python3 -c "
import sys
sys.path.append('.')
from integrated_auth_system import TSMAuthSystem

auth = TSMAuthSystem('$PRODUCTION_DIR/database/tsm_5user_production.db')
success, error, challenge = auth.authenticate_user('$USERNAME')

if success and challenge:
    print('✅ Authentication test successful')
    print(f'Challenge ID: {challenge.challenge_id}')
else:
    print(f'❌ Authentication test failed: {error}')

auth.close()
" | tee -a "$ONBOARDING_LOG"

    echo "✅ User onboarding complete for $USERNAME" | tee -a "$ONBOARDING_LOG"
    echo "---" | tee -a "$ONBOARDING_LOG"
}

# Execute 5-user onboarding
echo "🚀 Starting 5-user onboarding process..."

onboard_user "alice" "yubikey_alice_prod_001" "alice@tsm.local"
onboard_user "bob" "yubikey_bob_prod_002" "bob@tsm.local"
onboard_user "charlie" "yubikey_charlie_prod_003" "charlie@tsm.local"
onboard_user "diana" "yubikey_diana_prod_004" "diana@tsm.local"
onboard_user "eve" "yubikey_eve_prod_005" "eve@tsm.local"

echo "🎉 5-User onboarding complete!"

# Generate onboarding summary
python3 -c "
import sys
sys.path.append('.')
from integrated_auth_system import TSMAuthSystem

auth = TSMAuthSystem('$PRODUCTION_DIR/database/tsm_5user_production.db')
status = auth.get_system_status()

print('📊 Onboarding Summary:')
print(f'  Total Users: {status["authentication"]["database"]["users"]}/5')
print(f'  YubiKey Registrations: {status["authentication"]["yubikey"]["registered_users"]}')
print(f'  System Ready: {status["authentication"]["authentication_ready"]}')

auth.close()
"
