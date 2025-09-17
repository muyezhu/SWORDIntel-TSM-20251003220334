#!/usr/bin/env python3
# TSM Session Management Optimization - OPTIMIZER Agent
# Session performance optimization for 5-user deployment

import sys
sys.path.append('.')

import time
import logging
from storage_simple import TSMSimpleStorage

logging.basicConfig(level=logging.INFO, format='%(asctime)s | SESSION-OPTIMIZER | %(message)s')
logger = logging.getLogger(__name__)

class SessionOptimizer:
    def __init__(self):
        self.storage = TSMSimpleStorage("production/sessions_optimized")
        self.session_cache = {}
        self.max_cache_size = 100  # Optimized for 5 users

    def optimize_session_storage(self):
        """Optimize session storage for 5-user deployment"""
        try:
            logger.info("📄 Optimizing session storage...")

            # Test session storage performance
            test_sessions = []
            storage_times = []

            for user_id in range(1, 6):  # 5 users
                for session_id in range(1, 6):  # 5 sessions each
                    start_time = time.time()

                    success = self.storage.store_session(
                        f"user{user_id}",
                        f"session_{user_id}_{session_id}",
                        f"Optimized session data {session_id}".encode(),
                        {"optimization_test": True, "user": user_id}
                    )

                    storage_time = (time.time() - start_time) * 1000  # ms

                    if success:
                        storage_times.append(storage_time)
                        test_sessions.append(f"user{user_id}/session_{user_id}_{session_id}")

            if storage_times:
                avg_storage_time = sum(storage_times) / len(storage_times)
                max_storage_time = max(storage_times)

                logger.info(f"📊 Session Storage Performance:")
                logger.info(f"  Sessions created: {len(test_sessions)}")
                logger.info(f"  Average time: {avg_storage_time:.1f}ms")
                logger.info(f"  Max time: {max_storage_time:.1f}ms")

                # Target: <100ms per session for 5-user deployment
                performance_target_met = avg_storage_time < 100

                return {
                    'success': True,
                    'sessions_tested': len(test_sessions),
                    'avg_storage_time_ms': avg_storage_time,
                    'max_storage_time_ms': max_storage_time,
                    'target_met': performance_target_met
                }
            else:
                return {'success': False, 'error': 'No sessions created'}

        except Exception as e:
            logger.error(f"❌ Session optimization failed: {e}")
            return {'success': False, 'error': str(e)}

if __name__ == "__main__":
    optimizer = SessionOptimizer()
    result = optimizer.optimize_session_storage()
    print(f"Session Optimization Result: {result}")
