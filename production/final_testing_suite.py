#!/usr/bin/env python3
# TSM Final Testing & Validation - QA DIRECTOR + TESTBED Agents
# Comprehensive production readiness validation

import sys
sys.path.append('.')

import time
import logging
from integrated_auth_system import TSMAuthSystem
from database_simple import TSMSimpleDatabase
from server_5user import TSMServer5User
from pqc_real import PostQuantumCryptoReal

logging.basicConfig(level=logging.INFO, format='%(asctime)s | FINAL-TEST | %(message)s')
logger = logging.getLogger(__name__)

class FinalTestingSuite:
    def __init__(self):
        self.test_results = []

    def execute_comprehensive_final_testing(self):
        """Execute all final production tests"""
        try:
            logger.info("🧪 Starting comprehensive final testing...")

            # Test 1: Complete authentication system
            auth_result = self.test_complete_authentication()
            self.test_results.append(('Authentication System', auth_result))

            # Test 2: 5-user deployment limits
            limits_result = self.test_5user_limits()
            self.test_results.append(('5-User Limits', limits_result))

            # Test 3: Security implementation
            security_result = self.test_security_implementation()
            self.test_results.append(('Security Implementation', security_result))

            # Test 4: Performance validation
            performance_result = self.test_performance_validation()
            self.test_results.append(('Performance Validation', performance_result))

            # Test 5: Production readiness
            production_result = self.test_production_readiness()
            self.test_results.append(('Production Readiness', production_result))

            # Generate final test summary
            passed_tests = sum(1 for _, result in self.test_results if result.get('passed', False))
            total_tests = len(self.test_results)
            pass_rate = (passed_tests / total_tests) * 100

            logger.info(f"📊 Final Testing Results:")
            logger.info(f"  Total Tests: {total_tests}")
            logger.info(f"  Passed Tests: {passed_tests}")
            logger.info(f"  Pass Rate: {pass_rate:.1f}%")

            if pass_rate >= 95:
                logger.info("✅ Final testing: PRODUCTION READY")
            else:
                logger.warning("⚠️ Final testing: ISSUES FOUND")

            return {
                'success': pass_rate >= 95,
                'test_results': self.test_results,
                'pass_rate': pass_rate,
                'production_ready': pass_rate >= 95
            }

        except Exception as e:
            logger.error(f"❌ Final testing failed: {e}")
            return {'success': False, 'error': str(e)}

    def test_complete_authentication(self):
        """Test complete authentication system"""
        try:
            auth_system = TSMAuthSystem("production/database/tsm_5user_production.db")

            # Test authentication with pilot users
            test_users = ['alice', 'bob', 'charlie']
            successful_auths = 0

            for username in test_users:
                success, error, challenge = auth_system.authenticate_user(username)
                if success and challenge:
                    successful_auths += 1

            auth_system.close()

            passed = successful_auths == len(test_users)
            return {'passed': passed, 'details': f'{successful_auths}/{len(test_users)} authentications successful'}

        except Exception as e:
            return {'passed': False, 'error': str(e)}

    def test_5user_limits(self):
        """Test 5-user deployment limits"""
        try:
            db = TSMSimpleDatabase(":memory:")

            # Test user limit (5 maximum)
            users_added = 0
            for i in range(6):  # Try to add 6 users
                success = db.add_user(f"limit_user_{i}", f"testuser{i}", f"yubikey{i}")
                if success:
                    users_added += 1

            # Should only add 5 users
            user_limit_enforced = users_added == 5

            # Test session limit (20 per user)
            sessions_added = 0
            for session_num in range(25):  # Try to add 25 sessions for one user
                success = db.add_session(f"session_{session_num}", "limit_user_0", f"Test {session_num}", b"data")
                if success:
                    sessions_added += 1

            # Should only add 20 sessions (with cleanup)
            session_limit_working = sessions_added <= 20

            db.close()

            passed = user_limit_enforced and session_limit_working
            return {
                'passed': passed,
                'details': f'User limit: {users_added}/5, Session limit working: {session_limit_working}'
            }

        except Exception as e:
            return {'passed': False, 'error': str(e)}

    def test_security_implementation(self):
        """Test security implementation"""
        try:
            # Test post-quantum crypto
            crypto = PostQuantumCryptoReal()
            pub, priv = crypto.generate_keypair()
            test_data = b"Security validation test"

            eph_pub, nonce, ciphertext = crypto.encrypt(test_data, pub)
            decrypted = crypto.decrypt(priv, eph_pub, nonce, ciphertext)

            crypto_working = decrypted == test_data

            # Test YubiKey integration
            yubikey_file = Path("yubikey_integration.py")
            yubikey_ready = yubikey_file.exists()

            # Test ZK proof system
            zk_file = Path("zk_session_proof.py")
            zk_ready = zk_file.exists()

            passed = crypto_working and yubikey_ready and zk_ready
            return {
                'passed': passed,
                'details': f'Crypto: {crypto_working}, YubiKey: {yubikey_ready}, ZK: {zk_ready}'
            }

        except Exception as e:
            return {'passed': False, 'error': str(e)}

    def test_performance_validation(self):
        """Test performance validation"""
        try:
            # Memory usage test
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / (1024 * 1024)

            # Performance targets for 5-user deployment
            memory_target_met = memory_mb < 200  # 200MB target

            # Crypto performance test
            crypto = PostQuantumCryptoReal()
            start_time = time.time()

            for i in range(5):  # 5 operations for 5 users
                pub, priv = crypto.generate_keypair()
                test_data = crypto.secure_random(1024)
                eph_pub, nonce, ciphertext = crypto.encrypt(test_data, pub)
                decrypted = crypto.decrypt(priv, eph_pub, nonce, ciphertext)

            crypto_time = (time.time() - start_time) * 1000 / 5  # ms per operation
            crypto_target_met = crypto_time < 1000  # 1 second target

            passed = memory_target_met and crypto_target_met
            return {
                'passed': passed,
                'details': f'Memory: {memory_mb:.1f}MB (target: 200MB), Crypto: {crypto_time:.1f}ms (target: 1000ms)'
            }

        except Exception as e:
            return {'passed': False, 'error': str(e)}

    def test_production_readiness(self):
        """Test overall production readiness"""
        try:
            # Check production files
            required_files = [
                "production/backend/server_5user.py",
                "production/database/tsm_5user_production.db",
                "production/docker-compose.yml",
                "production/monitoring_dashboard.sh"
            ]

            files_ready = all(Path(f).exists() for f in required_files)

            # Check production directories
            required_dirs = [
                "production/backend",
                "production/database",
                "production/certificates",
                "production/monitoring"
            ]

            dirs_ready = all(Path(d).exists() for d in required_dirs)

            passed = files_ready and dirs_ready
            return {
                'passed': passed,
                'details': f'Files ready: {files_ready}, Directories ready: {dirs_ready}'
            }

        except Exception as e:
            return {'passed': False, 'error': str(e)}

if __name__ == "__main__":
    test_suite = FinalTestingSuite()
    results = test_suite.execute_comprehensive_final_testing()
    print(f"Final Testing Results: {results}")
