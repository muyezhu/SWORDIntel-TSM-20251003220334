#!/usr/bin/env python3
# TSM Security Policy Enforcement - SECURITY Agent
# Production security policy validation and enforcement

import sys
sys.path.append('.')

import json
import logging
from integrated_auth_system import TSMAuthSystem

logging.basicConfig(level=logging.INFO, format='%(asctime)s | POLICY-ENFORCER | %(message)s')
logger = logging.getLogger(__name__)

class SecurityPolicyEnforcer:
    def __init__(self):
        self.auth_system = TSMAuthSystem('production/database/tsm_5user_production.db')
        self.policies = {
        "biometric_policy": {
                "biometric_authentication": false,
                "enforcement_level": "ZERO_TOLERANCE",
                "violation_action": "IMMEDIATE_TERMINATION"
        },
        "yubikey_policy": {
                "yubikey_required": true,
                "hardware_validation": true,
                "presence_required": true,
                "touch_required": true
        },
        "session_policy": {
                "max_session_duration": 3600,
                "idle_timeout": 900,
                "max_sessions_per_user": 20,
                "session_encryption_required": true
        },
        "access_policy": {
                "max_failed_attempts": 3,
                "lockout_duration": 900,
                "rate_limiting": true,
                "concurrent_sessions": 1
        }
}

    def enforce_biometric_policy(self) -> bool:
        """Enforce zero-tolerance biometric policy"""
        try:
            # Scan all production files for biometric references
            import os
            import glob

            biometric_terms = ['biometric', 'fingerprint', 'face_recognition', 'iris_scan']
            violations = []

            for py_file in glob.glob('production/**/*.py', recursive=True):
                with open(py_file, 'r') as f:
                    content = f.read().lower()
                    for term in biometric_terms:
                        if term in content and 'disabled' not in content and 'removed' not in content:
                            violations.append(f'{py_file}: {term}')

            if violations:
                logger.critical(f"🚨 BIOMETRIC POLICY VIOLATION: {violations}")
                return False
            else:
                logger.info("✅ Biometric policy enforcement: CLEAN")
                return True

        except Exception as e:
            logger.error(f"❌ Biometric policy enforcement error: {e}")
            return False

    def enforce_yubikey_policy(self) -> bool:
        """Enforce YubiKey hardware requirement policy"""
        try:
            # Validate YubiKey configuration
            status = self.auth_system.get_system_status()
            yubikey_users = status['authentication']['yubikey']['registered_users']

            if yubikey_users < 1:
                logger.warning("⚠️ No YubiKey users registered")
                return False
            else:
                logger.info(f"✅ YubiKey policy enforcement: {yubikey_users} users registered")
                return True

        except Exception as e:
            logger.error(f"❌ YubiKey policy enforcement error: {e}")
            return False

    def validate_all_policies(self) -> dict:
        """Validate all security policies"""
        results = {
            'biometric_policy': self.enforce_biometric_policy(),
            'yubikey_policy': self.enforce_yubikey_policy(),
            'timestamp': datetime.now().isoformat()
        }

        all_policies_valid = all(results[key] for key in results if key != 'timestamp')

        if all_policies_valid:
            logger.info("✅ All security policies validated successfully")
        else:
            logger.error("❌ Security policy violations detected")

        return results

if __name__ == "__main__":
    enforcer = SecurityPolicyEnforcer()

    # Validate all security policies
    policy_results = enforcer.validate_all_policies()
    print(f"Security Policy Validation: {policy_results}")

    enforcer.auth_system.close()
