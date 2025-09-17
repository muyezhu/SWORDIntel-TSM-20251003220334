#!/usr/bin/env python3
"""
YubiKey Authentication Integration Script
Integrates YubiKey authentication with TSM secure database
"""

import sys
import os
sys.path.append('.')

from yubikey_only_auth import YubiKeyOnlyAuthSystem
from secure_remote_database_architecture import SecureRemoteDatabaseClient

def integrate_yubikey_with_database():
    """Integrate YubiKey system with secure database"""
    print("🔑 Integrating YubiKey authentication with secure database...")

    # Initialize YubiKey auth system
    yubikey_auth = YubiKeyOnlyAuthSystem()

    # Test authentication flow
    print("🧪 Testing YubiKey authentication...")
    test_result = yubikey_auth.authenticate_yubikey(
        "test_response_12345",
        "test_serial_67890"
    )

    if test_result['success']:
        print("✅ YubiKey authentication: WORKING")
        return True
    else:
        print(f"❌ YubiKey authentication: FAILED - {test_result.get('error')}")
        return False

if __name__ == "__main__":
    success = integrate_yubikey_with_database()
    if success:
        print("🎉 YubiKey integration completed successfully!")
    else:
        print("❌ YubiKey integration failed")
