#!/usr/bin/env python3
"""
YubiKey Authentication Simulation for TSM Web Panel
Simulates YubiKey challenge/response for testing web panel authentication
"""

import hashlib
import time
import secrets

def simulate_yubikey_response(yubikey_serial="261505"):
    """Simulate YubiKey HMAC-SHA1 challenge/response"""

    # Simulate YubiKey challenge/response
    challenge = f"TSM_AUTH_{int(time.time())}"

    # Simulate HMAC-SHA1 response (what YubiKey would generate)
    yubikey_secret = f"yubikey_secret_{yubikey_serial}"
    response_data = f"{challenge}:{yubikey_secret}:{time.time()}"

    # Generate simulated response
    response_hash = hashlib.sha256(response_data.encode()).hexdigest()[:32]

    print("🔑 YubiKey Authentication Simulation")
    print("=" * 40)
    print(f"YubiKey Serial: {yubikey_serial}")
    print(f"Challenge: {challenge}")
    print(f"Response: {response_hash}")
    print("")
    print("📱 Use this response in the web panel:")
    print(f"YubiKey Response: {response_hash}")
    print(f"YubiKey Serial: {yubikey_serial}")
    print("")
    print("🌐 Web Panel Access:")
    print("1. Open: https://127.0.0.1:8443")
    print("2. Enter the response above")
    print("3. Click 'Authenticate with YubiKey'")
    print("4. Access 500-session management dashboard")

    return response_hash

if __name__ == "__main__":
    # Generate authentication response for YubiKey serial 261505
    response = simulate_yubikey_response("261505")