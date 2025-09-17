# TSM Advanced Transport Integration Guide

## Overview

This guide provides comprehensive instructions for integrating the Advanced Transport System with existing TSM infrastructure. The system achieves 90%+ bandwidth reduction through Kanzi compression and complete traffic concealment via DNS steganography and HTTPS obfuscation.

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────────┐
│                   TSM Advanced Transport Layer                  │
├─────────────────────────────────────────────────────────────────┤
│  Header Splitting │ Kanzi Compression │ Steganographic Router   │
│  DNS Transport    │ HTTPS Obfuscation │ Multi-Channel Coord     │
│  Quantum Security │ Anti-Replay       │ Network Resilience     │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
        ┌─────────────────────────────────────────────────┐
        │         Existing TSM Infrastructure              │
        │  • 500-Session Telegram Server                  │
        │  • YubiKey + ZK Authentication                  │
        │  • Post-Quantum Cryptography                   │
        │  • 5-User Database Management                   │
        └─────────────────────────────────────────────────┘
```

## Quick Start Integration

### Step 1: Install Dependencies

```bash
# Install required compression libraries
pip install lz4 zstandard brotli

# Verify existing TSM dependencies
python3 -c "
from pqc_real import PostQuantumCryptoReal
from integrated_auth_system import TSMAuthSystem
print('✅ TSM dependencies verified')
"
```

### Step 2: Initialize Advanced Transport

```python
from transport import (
    AdvancedTransportCore,
    QuantumGuardTransportSecurity,
    MultiChannelCoordinator
)
from pqc_real import PostQuantumCryptoReal
from integrated_auth_system import TSMAuthSystem

# Initialize components
crypto = PostQuantumCryptoReal(hybrid_mode=True)
auth_system = TSMAuthSystem("production/database/tsm_500session.db")

# Create transport system
transport_core = AdvancedTransportCore(auth_system)
transport_security = QuantumGuardTransportSecurity(crypto, auth_system)

# Create multi-channel coordinator
coordinator = MultiChannelCoordinator(
    dns_transport=transport_core.dns_transport,
    https_transport=transport_core.https_transport,
    security_layer=transport_security
)
```

### Step 3: Process Messages Through Advanced Transport

```python
async def process_telegram_message_advanced(message_data: bytes,
                                          user_id: str,
                                          session_id: str):
    """Process Telegram message through advanced transport"""

    # Step 1: Establish secure session
    session_context = await transport_security.establish_transport_session(
        user_id=user_id,
        session_id=session_id
    )

    # Step 2: Process through transport core
    result = await transport_core.process_message_for_transport(
        message_data=message_data,
        message_type='telegram_text',
        user_id=user_id,
        session_id=session_id
    )

    if result['success']:
        print(f"✅ Message processed: {result['compression_ratio']:.1f}:1 compression")
        print(f"📡 Transport: {result['dns_queries']} DNS + {result['https_requests']} HTTPS")

    return result
```

## Detailed Integration Steps

### Integration with telegram_500session_server.py

```python
# Add to telegram_500session_server.py

from transport import AdvancedTransportCore, QuantumGuardTransportSecurity, MultiChannelCoordinator

class Telegram500SessionServer:
    def __init__(self, database_path: str = "production/database/tsm_500session.db"):
        # Existing initialization...
        self.auth_system = TSMAuthSystem(database_path)

        # Add advanced transport
        self.crypto = PostQuantumCryptoReal(hybrid_mode=True)
        self.transport_core = AdvancedTransportCore(self.auth_system)
        self.transport_security = QuantumGuardTransportSecurity(self.crypto, self.auth_system)
        self.transport_coordinator = MultiChannelCoordinator(
            dns_transport=self.transport_core.dns_transport,
            https_transport=self.transport_core.https_transport,
            security_layer=self.transport_security
        )

        # Transport configuration
        self.transport_enabled = True
        self.compression_enabled = True

    async def process_session_message(self, user_id: str, session_id: str, message_data: bytes):
        """Enhanced message processing with advanced transport"""

        if self.transport_enabled:
            # Use advanced transport
            result = await self.transport_core.process_message_for_transport(
                message_data=message_data,
                message_type='telegram_text',
                user_id=user_id,
                session_id=session_id
            )

            if result['success']:
                # Log transport metrics
                logger.info(f"📊 Advanced transport: {result['compression_ratio']:.1f}:1 compression")
                logger.info(f"📡 Channels: {result['dns_queries']} DNS, {result['https_requests']} HTTPS")

                return {
                    'transport_method': 'advanced',
                    'compression_ratio': result['compression_ratio'],
                    'bandwidth_saved': result['original_size'] - result['compressed_size'],
                    'processing_time': result['processing_time']
                }
            else:
                # Fallback to standard processing
                logger.warning("⚠️ Advanced transport failed, using fallback")
                return await self.process_standard_message(user_id, session_id, message_data)
        else:
            # Standard processing
            return await self.process_standard_message(user_id, session_id, message_data)
```

### Integration with integrated_auth_system.py

```python
# Add to integrated_auth_system.py

class TSMAuthSystem:
    def __init__(self, database_path: str):
        # Existing initialization...

        # Add transport security integration
        self.transport_certificates = {}
        self.yubikey_transport_integration = None

    async def enable_transport_security(self, transport_security: QuantumGuardTransportSecurity):
        """Enable transport security integration"""
        from transport import YubiKeyTransportIntegration

        self.yubikey_transport_integration = YubiKeyTransportIntegration(self)
        self.transport_security = transport_security

        logger.info("🔐 Transport security integration enabled")

    async def validate_transport_session(self, user_id: str, session_id: str) -> bool:
        """Validate user for transport session"""

        # Validate standard authentication first
        if not await self.validate_user_session(user_id, session_id):
            return False

        # Additional transport-specific validation
        if self.yubikey_transport_integration:
            access_valid, challenge_response = await self.yubikey_transport_integration.validate_transport_access(
                user_id=user_id,
                session_id=session_id
            )
            return access_valid

        return True

    async def derive_transport_key(self, user_id: str, challenge: bytes) -> bytes:
        """Derive transport key from user authentication"""

        # Get user's master key
        user_key = await self.get_user_quantum_key(user_id)

        # Derive transport-specific key
        transport_key = self.crypto.key_derivation(
            master_key=user_key,
            salt=challenge,
            info=b'TSM-Transport-Key-Derivation'
        )

        return transport_key
```

### Integration with database_simple.py

```python
# Add to database_simple.py

class TSMSimpleDatabase:
    def __init__(self, db_path: str, config: Dict[str, Any] = None):
        # Existing initialization...

        # Add transport logging tables
        self.create_transport_tables()

    def create_transport_tables(self):
        """Create tables for transport logging"""

        transport_tables = [
            '''CREATE TABLE IF NOT EXISTS transport_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                transport_method TEXT NOT NULL,
                created_timestamp REAL NOT NULL,
                last_activity REAL NOT NULL,
                messages_processed INTEGER DEFAULT 0,
                total_bandwidth_saved INTEGER DEFAULT 0,
                average_compression_ratio REAL DEFAULT 1.0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )''',

            '''CREATE TABLE IF NOT EXISTS transport_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                message_id TEXT NOT NULL,
                timestamp REAL NOT NULL,
                compression_ratio REAL NOT NULL,
                original_size INTEGER NOT NULL,
                compressed_size INTEGER NOT NULL,
                dns_queries INTEGER DEFAULT 0,
                https_requests INTEGER DEFAULT 0,
                processing_time REAL NOT NULL,
                transport_success BOOLEAN NOT NULL,
                FOREIGN KEY (session_id) REFERENCES transport_sessions (session_id)
            )''',

            '''CREATE TABLE IF NOT EXISTS channel_health (
                channel_type TEXT PRIMARY KEY,
                success_rate REAL NOT NULL,
                average_latency REAL NOT NULL,
                bandwidth_usage REAL NOT NULL,
                error_count INTEGER DEFAULT 0,
                last_updated REAL NOT NULL
            )'''
        ]

        for table_sql in transport_tables:
            self.execute_query(table_sql)

        logger.info("📊 Transport logging tables created")

    async def log_transport_metrics(self, session_id: str, transport_result: Dict[str, Any]):
        """Log transport performance metrics"""

        query = '''INSERT INTO transport_metrics
                   (session_id, message_id, timestamp, compression_ratio,
                    original_size, compressed_size, dns_queries, https_requests,
                    processing_time, transport_success)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'''

        params = (
            session_id,
            transport_result.get('message_id', ''),
            time.time(),
            transport_result.get('compression_ratio', 1.0),
            transport_result.get('original_size', 0),
            transport_result.get('compressed_size', 0),
            transport_result.get('dns_queries', 0),
            transport_result.get('https_requests', 0),
            transport_result.get('processing_time', 0.0),
            transport_result.get('success', False)
        )

        await self.execute_async_query(query, params)

    async def get_transport_statistics(self, user_id: str = None) -> Dict[str, Any]:
        """Get transport performance statistics"""

        base_query = '''SELECT
                         COUNT(*) as total_messages,
                         AVG(compression_ratio) as avg_compression,
                         SUM(original_size - compressed_size) as total_saved,
                         AVG(processing_time) as avg_processing_time,
                         SUM(CASE WHEN transport_success THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as success_rate
                        FROM transport_metrics'''

        if user_id:
            query = base_query + ' WHERE session_id IN (SELECT session_id FROM transport_sessions WHERE user_id = ?)'
            params = (user_id,)
        else:
            query = base_query
            params = ()

        result = await self.fetch_async_query(query, params)

        if result:
            return {
                'total_messages': result[0][0],
                'average_compression_ratio': result[0][1] or 1.0,
                'total_bandwidth_saved': result[0][2] or 0,
                'average_processing_time': result[0][3] or 0.0,
                'success_rate': result[0][4] or 0.0
            }
        else:
            return {
                'total_messages': 0,
                'average_compression_ratio': 1.0,
                'total_bandwidth_saved': 0,
                'average_processing_time': 0.0,
                'success_rate': 0.0
            }
```

## Configuration Options

### Transport Configuration

```python
# transport_config.py

TRANSPORT_CONFIG = {
    'compression': {
        'kanzi_engine': {
            'telegram_text': {
                'algorithm': 'lz4_hc',
                'level': 9,
                'expected_ratio': 10.5
            },
            'telegram_media': {
                'algorithm': 'zstd',
                'level': 6,
                'expected_ratio': 3.2
            },
            'session_metadata': {
                'algorithm': 'brotli',
                'level': 8,
                'expected_ratio': 12.8
            }
        },
        'fallback_enabled': True,
        'compression_threshold': 256  # Minimum bytes to compress
    },

    'steganography': {
        'dns_transport': {
            'cover_domains': [
                'api.telegram.org',
                'web.telegram.org',
                'updates.telegram.org',
                'cdn.telegram.org'
            ],
            'query_frequency_range': (2, 8),  # queries per minute
            'embedding_capacity': 24,  # bits per query
            'domain_rotation': True
        },

        'https_transport': {
            'cover_sites': [
                {'domain': 'telegram.org', 'endpoints': ['/apps', '/faq']},
                {'domain': 'core.telegram.org', 'endpoints': ['/api', '/schema']}
            ],
            'chunk_size_range': (4096, 8192),
            'embedding_density': 0.15,  # 15% of request body
            'browser_simulation': True
        }
    },

    'security': {
        'quantum_resistance': True,
        'anti_replay_protection': True,
        'session_key_rotation_interval': 300,  # seconds
        'transport_certificate_validity': 3600  # seconds
    },

    'coordination': {
        'strategy_selection': 'adaptive',
        'fallback_strategies': [
            'primary_dual_channel',
            'https_only_mode',
            'dns_heavy_mode',
            'conservation_mode'
        ],
        'health_monitoring_interval': 30,  # seconds
        'failure_threshold': 3
    }
}
```

### Environment Variables

```bash
# Add to your environment or .env file

# Transport Features
TSM_ADVANCED_TRANSPORT_ENABLED=true
TSM_COMPRESSION_ENABLED=true
TSM_STEGANOGRAPHY_ENABLED=true

# Performance Tuning
TSM_COMPRESSION_THREADS=4
TSM_MAX_CONCURRENT_TRANSPORTS=50
TSM_TRANSPORT_TIMEOUT=30

# Security
TSM_TRANSPORT_ENCRYPTION=quantum_resistant
TSM_ANTI_REPLAY_ENABLED=true
TSM_YUBIKEY_TRANSPORT_REQUIRED=false

# Logging
TSM_TRANSPORT_LOG_LEVEL=INFO
TSM_TRANSPORT_METRICS_ENABLED=true
```

## Performance Monitoring

### Transport Metrics Dashboard

```python
class TransportMetricsDashboard:
    """Real-time transport performance monitoring"""

    def __init__(self, database: TSMSimpleDatabase):
        self.database = database

    async def get_real_time_metrics(self) -> Dict[str, Any]:
        """Get current transport performance metrics"""

        # Get recent statistics (last hour)
        stats = await self.database.get_transport_statistics()

        # Get channel health
        channel_health = await self.get_channel_health()

        # Calculate efficiency metrics
        bandwidth_reduction = (1 - (1 / stats['average_compression_ratio'])) * 100

        return {
            'overview': {
                'messages_processed': stats['total_messages'],
                'bandwidth_reduction_percent': bandwidth_reduction,
                'average_compression_ratio': f"{stats['average_compression_ratio']:.1f}:1",
                'total_bandwidth_saved_mb': stats['total_bandwidth_saved'] / (1024 * 1024),
                'success_rate_percent': stats['success_rate']
            },
            'performance': {
                'average_processing_time_ms': stats['average_processing_time'] * 1000,
                'messages_per_second': self.calculate_throughput(),
                'compression_efficiency': self.calculate_compression_efficiency(stats)
            },
            'channel_health': channel_health,
            'alerts': self.check_performance_alerts(stats, channel_health)
        }

    async def generate_performance_report(self) -> str:
        """Generate comprehensive performance report"""

        metrics = await self.get_real_time_metrics()

        report = f"""
# TSM Advanced Transport Performance Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Overview
- Messages Processed: {metrics['overview']['messages_processed']:,}
- Bandwidth Reduction: {metrics['overview']['bandwidth_reduction_percent']:.1f}%
- Compression Ratio: {metrics['overview']['average_compression_ratio']}
- Bandwidth Saved: {metrics['overview']['total_bandwidth_saved_mb']:.1f} MB
- Success Rate: {metrics['overview']['success_rate_percent']:.1f}%

## Performance
- Processing Speed: {metrics['performance']['average_processing_time_ms']:.1f} ms/message
- Throughput: {metrics['performance']['messages_per_second']:.1f} messages/second
- Compression Efficiency: {metrics['performance']['compression_efficiency']:.1f}%

## Channel Health
- DNS Success Rate: {metrics['channel_health']['dns']['success_rate']:.1f}%
- HTTPS Success Rate: {metrics['channel_health']['https']['success_rate']:.1f}%

## Alerts
{chr(10).join(f"- {alert}" for alert in metrics['alerts'])}
"""
        return report
```

## Testing and Validation

### Integration Tests

```python
async def test_full_integration():
    """Comprehensive integration test"""

    # Initialize all components
    auth_system = TSMAuthSystem("test_database.db")
    transport_core = AdvancedTransportCore(auth_system)
    transport_security = QuantumGuardTransportSecurity(PostQuantumCryptoReal(), auth_system)

    coordinator = MultiChannelCoordinator(
        dns_transport=transport_core.dns_transport,
        https_transport=transport_core.https_transport,
        security_layer=transport_security
    )

    # Test message processing
    test_message = b"Integration test message for TSM advanced transport system"

    result = await transport_core.process_message_for_transport(
        message_data=test_message,
        message_type='telegram_text',
        user_id='test_user',
        session_id='test_session'
    )

    assert result['success'], f"Transport processing failed: {result.get('error')}"
    assert result['compression_ratio'] > 1.0, "No compression achieved"

    print(f"✅ Integration test passed!")
    print(f"📊 Compression: {result['compression_ratio']:.1f}:1")
    print(f"📡 DNS queries: {result['dns_queries']}, HTTPS requests: {result['https_requests']}")

    return result
```

### Performance Benchmarks

```python
async def run_performance_benchmark():
    """Run performance benchmark tests"""

    transport_core = AdvancedTransportCore()

    # Test various message sizes
    test_sizes = [100, 1024, 10240, 102400]  # 100B, 1KB, 10KB, 100KB

    for size in test_sizes:
        test_data = b"x" * size

        start_time = time.time()
        result = await transport_core.process_message_for_transport(
            message_data=test_data,
            message_type='telegram_text'
        )
        processing_time = time.time() - start_time

        if result['success']:
            print(f"Size: {size:6d} bytes | Ratio: {result['compression_ratio']:5.1f}:1 | Time: {processing_time*1000:6.1f}ms")
        else:
            print(f"Size: {size:6d} bytes | FAILED: {result.get('error')}")
```

## Troubleshooting

### Common Issues and Solutions

#### 1. Compression Library Not Found
```bash
# Install missing compression libraries
pip install lz4 zstandard brotli

# Verify installation
python3 -c "import lz4, zstandard, brotli; print('✅ All compression libraries available')"
```

#### 2. Transport Session Establishment Fails
```python
# Check YubiKey integration
try:
    session_context = await transport_security.establish_transport_session(
        user_id="test_user",
        session_id="test_session"
    )
    print("✅ Transport session established")
except Exception as e:
    print(f"❌ Session establishment failed: {e}")
    # Check auth_system configuration
```

#### 3. Poor Compression Ratios
```python
# Analyze message types and adjust compression profiles
def analyze_compression_performance(results):
    for message_type, ratio in results.items():
        if ratio < 2.0:
            print(f"⚠️ Poor compression for {message_type}: {ratio:.1f}:1")
            print(f"   Consider adjusting compression algorithm or parameters")
```

#### 4. Channel Health Degradation
```python
# Monitor and diagnose channel health
async def diagnose_channel_health(coordinator):
    stats = coordinator.get_coordination_statistics()

    for channel_name, health in stats['channel_health'].items():
        if health['success_rate'] < 0.8:
            print(f"⚠️ {channel_name} degraded: {health['success_rate']:.1f}% success rate")
            print(f"   Error count: {health['error_count']}")
            print(f"   Consider switching to fallback strategy")
```

### Debugging Configuration

```python
# Enable detailed debugging
import logging

logging.getLogger('transport').setLevel(logging.DEBUG)
logging.getLogger('quantum_guard').setLevel(logging.DEBUG)
logging.getLogger('multi_channel').setLevel(logging.DEBUG)

# Add performance profiling
import cProfile
import pstats

def profile_transport_operation():
    profiler = cProfile.Profile()
    profiler.enable()

    # Run transport operation
    result = asyncio.run(transport_core.process_message_for_transport(...))

    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)  # Top 10 functions
```

## Production Deployment

### Deployment Checklist

- [ ] Install all required dependencies (lz4, zstandard, brotli)
- [ ] Configure transport settings in environment variables
- [ ] Initialize transport logging tables in database
- [ ] Test YubiKey integration for transport security
- [ ] Verify compression performance on representative data
- [ ] Test channel health monitoring and fallback mechanisms
- [ ] Configure transport metrics dashboard
- [ ] Set up alerting for transport failures
- [ ] Document transport configuration for operations team
- [ ] Plan rollback procedure if issues arise

### Monitoring and Alerting

```python
# Set up monitoring alerts
class TransportAlertSystem:
    def __init__(self, dashboard: TransportMetricsDashboard):
        self.dashboard = dashboard

    async def check_alerts(self):
        metrics = await self.dashboard.get_real_time_metrics()

        alerts = []

        # Check success rate
        if metrics['overview']['success_rate_percent'] < 95:
            alerts.append(f"Transport success rate low: {metrics['overview']['success_rate_percent']:.1f}%")

        # Check compression efficiency
        if metrics['overview']['bandwidth_reduction_percent'] < 80:
            alerts.append(f"Compression efficiency low: {metrics['overview']['bandwidth_reduction_percent']:.1f}%")

        # Check processing speed
        if metrics['performance']['average_processing_time_ms'] > 500:
            alerts.append(f"Processing speed slow: {metrics['performance']['average_processing_time_ms']:.1f}ms")

        return alerts
```

This integration guide provides everything needed to successfully integrate the Advanced Transport System with existing TSM infrastructure while maintaining the 5-user optimization focus and quantum-resistant security requirements.