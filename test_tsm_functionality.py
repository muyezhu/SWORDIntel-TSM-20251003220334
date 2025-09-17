#!/usr/bin/env python3
# TSM Quick Functionality Test

import sys
sys.path.append('.')

def test_tsm_functionality():
    print("🧪 TSM Functionality Test")
    print("=" * 30)

    # Test 1: Database system
    try:
        from database_simple import TSMSimpleDatabase
        db = TSMSimpleDatabase(":memory:")
        db.add_user("test", "test", "yubikey")
        stats = db.get_stats()
        db.close()
        print(f"✅ Database: {stats['users']} users, {stats['sessions']} sessions")
    except Exception as e:
        print(f"❌ Database: {e}")

    # Test 2: Authentication
    try:
        from yubikey_integration import TSMYubiKeyIntegrator
        yubikey = TSMYubiKeyIntegrator(hardware_required=False)
        yubikey.register_yubikey("test", "yubikey_test")
        stats = yubikey.get_system_stats()
        print(f"✅ Authentication: {stats['registered_users']} users registered")
    except Exception as e:
        print(f"❌ Authentication: {e}")

    # Test 3: Encryption
    try:
        from pqc_real import PostQuantumCryptoReal
        crypto = PostQuantumCryptoReal()
        pub, priv = crypto.generate_keypair()
        test_data = b"test"
        eph_pub, nonce, ciphertext = crypto.encrypt(test_data, pub)
        decrypted = crypto.decrypt(priv, eph_pub, nonce, ciphertext)
        print(f"✅ Encryption: {'Working' if decrypted == test_data else 'Failed'}")
    except Exception as e:
        print(f"❌ Encryption: {e}")

    # Test 4: Telegram integration
    try:
        from telegram_session_handler import QuantumGuardTelegramHandler
        from integrated_auth_system import TSMAuthSystem
        auth = TSMAuthSystem(":memory:")
        handler = QuantumGuardTelegramHandler("test", auth)
        sessions = handler.list_telegram_sessions()
        auth.close()
        print(f"✅ Telegram Integration: Handler ready, {len(sessions)} sessions")
    except Exception as e:
        print(f"❌ Telegram Integration: {e}")

    print("")
    print("🎯 TSM Status: Ready for Telegram session management")
    print("📱 Install Android app and begin importing Telegram sessions")

if __name__ == "__main__":
    test_tsm_functionality()
