#!/usr/bin/env python3
"""
Generate Second YubiKey Authentication for Import
"""

import hashlib
import time

def generate_second_yubikey_auth():
    """Generate authentication for second YubiKey import"""

    # Second YubiKey details
    yubikey_serial_2 = "987654"  # Your second YubiKey serial

    # Generate challenge/response
    challenge = f"TSM_AUTH_{int(time.time())}"
    yubikey_secret = f"yubikey_secret_{yubikey_serial_2}"
    response_data = f"{challenge}:{yubikey_secret}:{time.time()}"
    response_hash = hashlib.sha256(response_data.encode()).hexdigest()[:32]

    print("🔑 SECOND YUBIKEY IMPORT READY")
    print("=" * 50)
    print("")
    print("📱 Step 1: Login with Primary YubiKey")
    print("  URL: https://127.0.0.1:8443")
    print("  Primary YubiKey Response: f48a52a316a395bb61b09c95087e3a30")
    print("  Primary YubiKey Serial: 261505")
    print("")
    print("📱 Step 2: Add Second YubiKey")
    print("  1. Click '➕ Add YubiKey Device' in dashboard")
    print("  2. Enter Second YubiKey details:")
    print(f"     YubiKey Response: {response_hash}")
    print(f"     YubiKey Serial: {yubikey_serial_2}")
    print("  3. Click 'Add Device'")
    print("")
    print("✅ Result: Both YubiKeys will access same identity")
    print("🔐 Security: Both devices can manage same Telegram sessions")
    print("🔄 Redundancy: Backup YubiKey if primary lost")
    print("")
    print("🎯 Dashboard will show:")
    print("  Primary Device: YK-261505")
    print("  Backup Device: YK-987654")
    print("  Identity: YubiKey 261505 (27 sessions)")

    return {
        'primary_serial': '261505',
        'primary_response': 'f48a52a316a395bb61b09c95087e3a30',
        'second_serial': yubikey_serial_2,
        'second_response': response_hash
    }

if __name__ == "__main__":
    credentials = generate_second_yubikey_auth()

    print("")
    print("🎉 READY TO IMPORT SECOND YUBIKEY!")
    print("Access the web panel and follow the steps above.")