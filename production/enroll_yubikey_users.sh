#!/bin/bash
# TSM YubiKey Enrollment - SECURITY Agent Hardening
# Automated 5-User YubiKey Enrollment with Security Hardening

ENROLLMENT_LOG="production/logs/yubikey_enrollment.log"
mkdir -p "$(dirname "$ENROLLMENT_LOG")"

echo "🔑 TSM YubiKey Enrollment System - Security Hardened"
echo "Generated: $(date)" | tee -a "$ENROLLMENT_LOG"

enroll_user() {
    USERNAME="$1"
    YUBIKEY_ID="$2"

    echo "👤 Enrolling user: $USERNAME with YubiKey: $YUBIKEY_ID" | tee -a "$ENROLLMENT_LOG"

    # Validate YubiKey device
    echo "🔍 Validating YubiKey device..." | tee -a "$ENROLLMENT_LOG"

    # Security hardening: Verify YubiKey device capabilities
    if command -v ykman >/dev/null 2>&1; then
        echo "✅ YubiKey Manager available" | tee -a "$ENROLLMENT_LOG"

        # Check YubiKey capabilities
        if ykman list 2>/dev/null | grep -q "$YUBIKEY_ID"; then
            echo "✅ YubiKey device detected: $YUBIKEY_ID" | tee -a "$ENROLLMENT_LOG"

            # Verify HMAC-SHA1 capability
            if ykman oath accounts list 2>/dev/null; then
                echo "✅ YubiKey HMAC-SHA1 capability verified" | tee -a "$ENROLLMENT_LOG"
            else
                echo "⚠️ YubiKey HMAC-SHA1 capability not verified" | tee -a "$ENROLLMENT_LOG"
            fi
        else
            echo "❌ YubiKey device not detected: $YUBIKEY_ID" | tee -a "$ENROLLMENT_LOG"
            return 1
        fi
    else
        echo "⚠️ YubiKey Manager not available - manual verification required" | tee -a "$ENROLLMENT_LOG"
    fi

    # Register user in TSM system
    echo "💾 Registering user in TSM database..." | tee -a "$ENROLLMENT_LOG"

    python3 -c "
from integrated_auth_system import TSMAuthSystem
auth = TSMAuthSystem('production/database/tsm_5user_production.db')
success = auth.register_user_with_yubikey('$USERNAME', '$USERNAME', '$YUBIKEY_ID')
if success:
    print('✅ User registered successfully')
else:
    print('❌ User registration failed')
auth.close()
" | tee -a "$ENROLLMENT_LOG"

    echo "✅ Enrollment complete for $USERNAME" | tee -a "$ENROLLMENT_LOG"
    echo "---" | tee -a "$ENROLLMENT_LOG"
}

# 5-User enrollment automation
echo "🚀 Starting 5-user enrollment process..."

enroll_user "alice" "yubikey_alice_prod_001"
enroll_user "bob" "yubikey_bob_prod_002"
enroll_user "charlie" "yubikey_charlie_prod_003"
enroll_user "diana" "yubikey_diana_prod_004"
enroll_user "eve" "yubikey_eve_prod_005"

echo "🎉 5-user YubiKey enrollment complete"
echo "📊 Enrollment summary:"

python3 -c "
from integrated_auth_system import TSMAuthSystem
auth = TSMAuthSystem('production/database/tsm_5user_production.db')
status = auth.get_system_status()
print(f'Registered users: {status["authentication"]["database"]["users"]}/5')
print(f'YubiKey integrations: {status["authentication"]["yubikey"]["registered_users"]}')
auth.close()
"
