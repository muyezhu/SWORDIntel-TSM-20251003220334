#!/usr/bin/env python3
"""
Configuration Management for Steganographic Parameters
Created by CONSTRUCTOR agent with ARCHITECT and QUANTUMGUARD coordination

This module provides comprehensive configuration management for all steganographic
parameters, compression settings, security configurations, and performance tuning
for the advanced transport system. Ensures consistent, secure, and optimized
operation across all components.
"""

import os
import json
import time
import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union, Any, Type
from dataclasses import dataclass, field, asdict
from enum import Enum
import configparser
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)


class ConfigurationScope(Enum):
    """Configuration scopes for different components"""
    GLOBAL = "global"
    COMPRESSION = "compression"
    DNS_STEGANOGRAPHY = "dns_steganography"
    HTTPS_OBFUSCATION = "https_obfuscation"
    SECURITY = "security"
    PERFORMANCE = "performance"
    MONITORING = "monitoring"
    TESTING = "testing"


class ConfigurationFormat(Enum):
    """Supported configuration formats"""
    JSON = "json"
    YAML = "yaml"
    INI = "ini"
    ENCRYPTED = "encrypted"


@dataclass
class GlobalTransportConfig:
    """Global transport system configuration"""
    system_name: str = "TSM Advanced Transport"
    version: str = "1.0.0"
    environment: str = "production"  # production, staging, development
    debug_mode: bool = False

    # Transport features
    compression_enabled: bool = True
    dns_steganography_enabled: bool = True
    https_obfuscation_enabled: bool = True
    multi_channel_coordination: bool = True

    # Resource limits
    max_sessions: int = 500
    max_users: int = 5
    max_concurrent_transports: int = 50

    # Paths
    data_directory: str = "/tmp/tsm_transport"
    log_directory: str = "/var/log/tsm_transport"
    cache_directory: str = "/tmp/tsm_cache"

    # Timeouts
    transport_timeout: int = 30  # seconds
    connection_timeout: int = 10  # seconds
    retry_timeout: int = 5  # seconds


@dataclass
class CompressionConfig:
    """Compression system configuration"""
    # Kanzi compression settings
    default_algorithm: str = "kanzi_lz4_hc"
    enable_adaptive_selection: bool = True

    # Algorithm profiles
    telegram_text_algorithm: str = "kanzi_lz4_hc"
    telegram_text_level: int = 9
    telegram_text_expected_ratio: float = 10.5

    telegram_media_algorithm: str = "kanzi_zstd"
    telegram_media_level: int = 6
    telegram_media_expected_ratio: float = 3.2

    session_metadata_algorithm: str = "kanzi_bwt"
    session_metadata_level: int = 8
    session_metadata_expected_ratio: float = 12.8

    # Performance settings
    compression_threads: int = 4
    memory_limit_mb: int = 256
    chunk_size_kb: int = 64

    # Quality thresholds
    minimum_compression_ratio: float = 1.5
    maximum_compression_time_ms: int = 100
    compression_timeout_seconds: int = 30


@dataclass
class DNSSteganographyConfig:
    """DNS steganography configuration"""
    # Cover domains
    cover_domains: List[str] = field(default_factory=lambda: [
        'api.telegram.org',
        'web.telegram.org',
        'updates.telegram.org',
        'cdn.telegram.org',
        'core.telegram.org',
        'desktop.telegram.org'
    ])

    # Timing parameters
    query_frequency_min_per_minute: int = 2
    query_frequency_max_per_minute: int = 8
    timing_jitter_min_ms: int = 200
    timing_jitter_max_ms: int = 2000

    # Encoding parameters
    embedding_capacity_bits_per_query: int = 24
    max_subdomain_length: int = 63
    domain_rotation_enabled: bool = True
    case_modulation_enabled: bool = True

    # Legitimacy parameters
    process_real_responses: bool = True
    cache_dns_responses: bool = True
    follow_dns_standards: bool = True
    legitimacy_score_threshold: float = 0.95

    # Security parameters
    anti_detection_enabled: bool = True
    random_legitimate_queries: bool = True
    legitimate_query_ratio: float = 0.3

    # Performance parameters
    max_concurrent_queries: int = 10
    query_timeout_seconds: int = 5
    dns_cache_ttl_seconds: int = 300


@dataclass
class HTTPSObfuscationConfig:
    """HTTPS obfuscation configuration"""
    # Cover sites configuration
    cover_sites: List[Dict[str, Any]] = field(default_factory=lambda: [
        {
            "domain": "telegram.org",
            "endpoints": ["/apps", "/faq", "/privacy", "/tos", "/blog"],
            "supports_post": True,
            "typical_request_size": 6144,
            "max_request_size": 16384
        },
        {
            "domain": "core.telegram.org",
            "endpoints": ["/api", "/schema", "/methods", "/constructor"],
            "supports_post": True,
            "typical_request_size": 8192,
            "max_request_size": 32768
        },
        {
            "domain": "desktop.telegram.org",
            "endpoints": ["/changelog", "/download", "/release-notes"],
            "supports_post": False,
            "typical_request_size": 4096,
            "max_request_size": 8192
        }
    ])

    # Chunking parameters
    chunk_size_min_bytes: int = 4096
    chunk_size_max_bytes: int = 8192
    max_chunks_per_request: int = 1
    chunk_overlap_ratio: float = 0.0

    # Obfuscation parameters
    embedding_density: float = 0.15  # 15% of request body
    offset_randomization: bool = True
    cover_data_padding: bool = True
    browser_simulation: bool = True

    # Request parameters
    user_agent_rotation: bool = True
    request_header_randomization: bool = True
    cookie_handling: bool = True
    referer_chain_simulation: bool = True

    # Performance parameters
    concurrent_requests: int = 5
    request_timeout_seconds: int = 30
    retry_attempts: int = 3
    rate_limit_requests_per_minute: int = 20

    # SSL parameters
    ssl_verification: bool = True
    ssl_ciphers: str = "ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS"


@dataclass
class SecurityConfig:
    """Security configuration"""
    # Quantum security
    quantum_resistance_enabled: bool = True
    post_quantum_algorithms: List[str] = field(default_factory=lambda: [
        "CRYSTALS-Kyber",
        "CRYSTALS-Dilithium",
        "SPHINCS+"
    ])

    # Anti-replay protection
    anti_replay_enabled: bool = True
    sequence_window_size: int = 1000
    max_session_age_seconds: int = 3600

    # YubiKey integration
    yubikey_required: bool = False
    yubikey_challenge_timeout_seconds: int = 30
    transport_certificate_validity_seconds: int = 3600

    # Session security
    session_key_rotation_interval_seconds: int = 300
    transport_encryption_algorithm: str = "AES-256-GCM"
    key_derivation_function: str = "HKDF-SHA256"

    # Integrity verification
    message_integrity_checking: bool = True
    header_checksum_algorithm: str = "CRC32"
    payload_checksum_algorithm: str = "SHA3-256"

    # Detection avoidance
    traffic_analysis_protection: bool = True
    timing_attack_protection: bool = True
    side_channel_protection: bool = True


@dataclass
class PerformanceConfig:
    """Performance configuration"""
    # Throughput targets
    target_compression_ratio: float = 8.0
    target_bandwidth_reduction_percent: float = 90.0
    target_processing_latency_ms: int = 50
    target_end_to_end_latency_ms: int = 2000

    # Resource limits
    memory_limit_per_session_kb: int = 512
    cpu_limit_per_session_percent: float = 0.2
    max_memory_usage_mb: int = 256
    max_cpu_usage_percent: float = 20.0

    # Optimization settings
    enable_parallel_processing: bool = True
    enable_adaptive_algorithms: bool = True
    enable_caching: bool = True
    enable_compression_prediction: bool = True

    # Cache settings
    cache_size_mb: int = 64
    cache_ttl_seconds: int = 3600
    cache_compression_enabled: bool = True

    # Monitoring intervals
    metrics_collection_interval_seconds: int = 30
    performance_reporting_interval_seconds: int = 300
    health_check_interval_seconds: int = 60


@dataclass
class MonitoringConfig:
    """Monitoring and logging configuration"""
    # Logging configuration
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_rotation_size_mb: int = 100
    log_retention_days: int = 30

    # Metrics collection
    enable_metrics: bool = True
    metrics_retention_days: int = 7
    detailed_metrics: bool = False

    # Performance monitoring
    enable_performance_monitoring: bool = True
    performance_alert_thresholds: Dict[str, float] = field(default_factory=lambda: {
        "compression_ratio_min": 2.0,
        "success_rate_min": 0.95,
        "latency_max_ms": 5000,
        "memory_usage_max_mb": 512,
        "cpu_usage_max_percent": 50.0
    })

    # Alerting
    enable_alerting: bool = True
    alert_channels: List[str] = field(default_factory=lambda: ["log", "email"])
    alert_cooldown_minutes: int = 15

    # Health checks
    enable_health_checks: bool = True
    health_check_endpoints: List[str] = field(default_factory=lambda: [
        "/health",
        "/metrics",
        "/status"
    ])


class ConfigurationManager:
    """Manages all transport system configurations"""

    def __init__(self, config_root: str, encryption_key: bytes = None):
        self.config_root = Path(config_root)
        self.config_root.mkdir(parents=True, exist_ok=True)

        # Encryption for sensitive configurations
        self.encryption_key = encryption_key or Fernet.generate_key()
        self.cipher = Fernet(self.encryption_key)

        # Configuration cache
        self._config_cache = {}
        self._config_timestamps = {}

        # Configuration schemas
        self._config_schemas = {
            ConfigurationScope.GLOBAL: GlobalTransportConfig,
            ConfigurationScope.COMPRESSION: CompressionConfig,
            ConfigurationScope.DNS_STEGANOGRAPHY: DNSSteganographyConfig,
            ConfigurationScope.HTTPS_OBFUSCATION: HTTPSObfuscationConfig,
            ConfigurationScope.SECURITY: SecurityConfig,
            ConfigurationScope.PERFORMANCE: PerformanceConfig,
            ConfigurationScope.MONITORING: MonitoringConfig
        }

    def load_configuration(self,
                         scope: ConfigurationScope,
                         format: ConfigurationFormat = ConfigurationFormat.JSON,
                         use_cache: bool = True) -> Any:
        """Load configuration for specified scope"""

        config_file = self._get_config_file_path(scope, format)

        # Check cache first
        if use_cache and scope in self._config_cache:
            cached_config, cached_time = self._config_cache[scope], self._config_timestamps[scope]
            if config_file.exists() and config_file.stat().st_mtime <= cached_time:
                logger.debug(f"📋 Using cached configuration for {scope.value}")
                return cached_config

        logger.info(f"📖 Loading configuration: {scope.value}")

        try:
            if not config_file.exists():
                # Create default configuration
                default_config = self._create_default_configuration(scope)
                self.save_configuration(scope, default_config, format)
                return default_config

            # Load configuration from file
            if format == ConfigurationFormat.JSON:
                config_data = self._load_json_config(config_file)
            elif format == ConfigurationFormat.YAML:
                config_data = self._load_yaml_config(config_file)
            elif format == ConfigurationFormat.INI:
                config_data = self._load_ini_config(config_file)
            elif format == ConfigurationFormat.ENCRYPTED:
                config_data = self._load_encrypted_config(config_file)
            else:
                raise ValueError(f"Unsupported configuration format: {format}")

            # Convert to dataclass
            schema_class = self._config_schemas[scope]
            config_obj = schema_class(**config_data)

            # Update cache
            self._config_cache[scope] = config_obj
            self._config_timestamps[scope] = time.time()

            logger.info(f"✅ Configuration loaded: {scope.value}")
            return config_obj

        except Exception as e:
            logger.error(f"❌ Failed to load configuration for {scope.value}: {e}")
            # Return default configuration as fallback
            return self._create_default_configuration(scope)

    def save_configuration(self,
                         scope: ConfigurationScope,
                         config: Any,
                         format: ConfigurationFormat = ConfigurationFormat.JSON) -> bool:
        """Save configuration for specified scope"""

        logger.info(f"💾 Saving configuration: {scope.value}")

        try:
            config_file = self._get_config_file_path(scope, format)
            config_file.parent.mkdir(parents=True, exist_ok=True)

            # Convert dataclass to dictionary
            if hasattr(config, '__dataclass_fields__'):
                config_data = asdict(config)
            else:
                config_data = config

            # Save in specified format
            if format == ConfigurationFormat.JSON:
                self._save_json_config(config_file, config_data)
            elif format == ConfigurationFormat.YAML:
                self._save_yaml_config(config_file, config_data)
            elif format == ConfigurationFormat.INI:
                self._save_ini_config(config_file, config_data)
            elif format == ConfigurationFormat.ENCRYPTED:
                self._save_encrypted_config(config_file, config_data)
            else:
                raise ValueError(f"Unsupported configuration format: {format}")

            # Update cache
            self._config_cache[scope] = config
            self._config_timestamps[scope] = time.time()

            logger.info(f"✅ Configuration saved: {scope.value}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to save configuration for {scope.value}: {e}")
            return False

    def get_complete_configuration(self) -> Dict[str, Any]:
        """Get complete configuration for all scopes"""

        logger.info("📚 Loading complete configuration")

        complete_config = {}

        for scope in ConfigurationScope:
            try:
                config = self.load_configuration(scope)
                complete_config[scope.value] = config
            except Exception as e:
                logger.warning(f"⚠️ Failed to load {scope.value} configuration: {e}")
                complete_config[scope.value] = self._create_default_configuration(scope)

        return complete_config

    def validate_configuration(self, scope: ConfigurationScope, config: Any) -> Tuple[bool, List[str]]:
        """Validate configuration for specified scope"""

        logger.debug(f"🔍 Validating configuration: {scope.value}")

        errors = []

        try:
            # Basic type checking
            schema_class = self._config_schemas[scope]
            if not isinstance(config, schema_class):
                if hasattr(config, '__dataclass_fields__'):
                    # Try to convert
                    config = schema_class(**asdict(config))
                else:
                    errors.append(f"Configuration must be of type {schema_class.__name__}")
                    return False, errors

            # Scope-specific validation
            if scope == ConfigurationScope.COMPRESSION:
                errors.extend(self._validate_compression_config(config))
            elif scope == ConfigurationScope.DNS_STEGANOGRAPHY:
                errors.extend(self._validate_dns_config(config))
            elif scope == ConfigurationScope.HTTPS_OBFUSCATION:
                errors.extend(self._validate_https_config(config))
            elif scope == ConfigurationScope.SECURITY:
                errors.extend(self._validate_security_config(config))
            elif scope == ConfigurationScope.PERFORMANCE:
                errors.extend(self._validate_performance_config(config))

            is_valid = len(errors) == 0

            if is_valid:
                logger.debug(f"✅ Configuration valid: {scope.value}")
            else:
                logger.warning(f"⚠️ Configuration validation failed: {scope.value}")

            return is_valid, errors

        except Exception as e:
            errors.append(f"Validation error: {str(e)}")
            return False, errors

    def _get_config_file_path(self, scope: ConfigurationScope, format: ConfigurationFormat) -> Path:
        """Get configuration file path"""

        extensions = {
            ConfigurationFormat.JSON: ".json",
            ConfigurationFormat.YAML: ".yaml",
            ConfigurationFormat.INI: ".ini",
            ConfigurationFormat.ENCRYPTED: ".enc"
        }

        filename = f"{scope.value}{extensions[format]}"
        return self.config_root / filename

    def _create_default_configuration(self, scope: ConfigurationScope) -> Any:
        """Create default configuration for scope"""

        schema_class = self._config_schemas[scope]
        return schema_class()

    def _load_json_config(self, config_file: Path) -> Dict[str, Any]:
        """Load JSON configuration"""

        with open(config_file, 'r') as f:
            return json.load(f)

    def _save_json_config(self, config_file: Path, config_data: Dict[str, Any]):
        """Save JSON configuration"""

        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2, default=str)

    def _load_yaml_config(self, config_file: Path) -> Dict[str, Any]:
        """Load YAML configuration"""

        try:
            import yaml
            with open(config_file, 'r') as f:
                return yaml.safe_load(f)
        except ImportError:
            raise ImportError("PyYAML required for YAML configuration format")

    def _save_yaml_config(self, config_file: Path, config_data: Dict[str, Any]):
        """Save YAML configuration"""

        try:
            import yaml
            with open(config_file, 'w') as f:
                yaml.dump(config_data, f, indent=2, default_flow_style=False)
        except ImportError:
            raise ImportError("PyYAML required for YAML configuration format")

    def _load_ini_config(self, config_file: Path) -> Dict[str, Any]:
        """Load INI configuration"""

        config = configparser.ConfigParser()
        config.read(config_file)

        # Convert to nested dictionary
        result = {}
        for section in config.sections():
            result[section] = dict(config[section])

        return result

    def _save_ini_config(self, config_file: Path, config_data: Dict[str, Any]):
        """Save INI configuration"""

        config = configparser.ConfigParser()

        for section, values in config_data.items():
            config[section] = {}
            for key, value in values.items():
                config[section][key] = str(value)

        with open(config_file, 'w') as f:
            config.write(f)

    def _load_encrypted_config(self, config_file: Path) -> Dict[str, Any]:
        """Load encrypted configuration"""

        with open(config_file, 'rb') as f:
            encrypted_data = f.read()

        decrypted_data = self.cipher.decrypt(encrypted_data)
        return json.loads(decrypted_data.decode('utf-8'))

    def _save_encrypted_config(self, config_file: Path, config_data: Dict[str, Any]):
        """Save encrypted configuration"""

        json_data = json.dumps(config_data, indent=2, default=str)
        encrypted_data = self.cipher.encrypt(json_data.encode('utf-8'))

        with open(config_file, 'wb') as f:
            f.write(encrypted_data)

    # Validation methods
    def _validate_compression_config(self, config: CompressionConfig) -> List[str]:
        """Validate compression configuration"""

        errors = []

        if config.minimum_compression_ratio < 1.0:
            errors.append("Minimum compression ratio must be >= 1.0")

        if config.compression_threads <= 0:
            errors.append("Compression threads must be > 0")

        if config.memory_limit_mb <= 0:
            errors.append("Memory limit must be > 0")

        if config.maximum_compression_time_ms <= 0:
            errors.append("Maximum compression time must be > 0")

        return errors

    def _validate_dns_config(self, config: DNSSteganographyConfig) -> List[str]:
        """Validate DNS steganography configuration"""

        errors = []

        if not config.cover_domains:
            errors.append("At least one cover domain must be specified")

        if config.query_frequency_min_per_minute >= config.query_frequency_max_per_minute:
            errors.append("Minimum query frequency must be less than maximum")

        if config.embedding_capacity_bits_per_query <= 0:
            errors.append("Embedding capacity must be > 0")

        if not (0.0 <= config.legitimacy_score_threshold <= 1.0):
            errors.append("Legitimacy score threshold must be between 0.0 and 1.0")

        return errors

    def _validate_https_config(self, config: HTTPSObfuscationConfig) -> List[str]:
        """Validate HTTPS obfuscation configuration"""

        errors = []

        if not config.cover_sites:
            errors.append("At least one cover site must be specified")

        if config.chunk_size_min_bytes >= config.chunk_size_max_bytes:
            errors.append("Minimum chunk size must be less than maximum")

        if not (0.0 <= config.embedding_density <= 1.0):
            errors.append("Embedding density must be between 0.0 and 1.0")

        if config.concurrent_requests <= 0:
            errors.append("Concurrent requests must be > 0")

        return errors

    def _validate_security_config(self, config: SecurityConfig) -> List[str]:
        """Validate security configuration"""

        errors = []

        if config.sequence_window_size <= 0:
            errors.append("Sequence window size must be > 0")

        if config.max_session_age_seconds <= 0:
            errors.append("Max session age must be > 0")

        if config.session_key_rotation_interval_seconds <= 0:
            errors.append("Key rotation interval must be > 0")

        return errors

    def _validate_performance_config(self, config: PerformanceConfig) -> List[str]:
        """Validate performance configuration"""

        errors = []

        if config.target_compression_ratio < 1.0:
            errors.append("Target compression ratio must be >= 1.0")

        if not (0.0 <= config.target_bandwidth_reduction_percent <= 100.0):
            errors.append("Bandwidth reduction percentage must be between 0 and 100")

        if config.memory_limit_per_session_kb <= 0:
            errors.append("Memory limit per session must be > 0")

        if config.max_memory_usage_mb <= 0:
            errors.append("Max memory usage must be > 0")

        return errors

    def export_configuration_template(self, scope: ConfigurationScope, format: ConfigurationFormat) -> str:
        """Export configuration template with documentation"""

        logger.info(f"📄 Exporting configuration template: {scope.value}")

        default_config = self._create_default_configuration(scope)

        if format == ConfigurationFormat.JSON:
            template = json.dumps(asdict(default_config), indent=2, default=str)
        elif format == ConfigurationFormat.YAML:
            import yaml
            template = yaml.dump(asdict(default_config), indent=2, default_flow_style=False)
        else:
            template = str(asdict(default_config))

        # Add documentation comments
        documentation = f"""
# {scope.value.upper()} CONFIGURATION TEMPLATE
# Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}
#
# This is a template configuration file for the {scope.value} component
# of the TSM Advanced Transport System. Modify values as needed for
# your specific deployment requirements.
#
# For detailed parameter documentation, refer to the configuration
# management documentation.

{template}
"""

        return documentation


# Factory functions and utilities
def create_configuration_manager(config_root: str, encryption_key: bytes = None) -> ConfigurationManager:
    """Create configuration manager"""
    return ConfigurationManager(config_root, encryption_key)

def load_transport_configuration(config_root: str) -> Dict[str, Any]:
    """Load complete transport configuration"""
    manager = ConfigurationManager(config_root)
    return manager.get_complete_configuration()

def validate_transport_configuration(config_root: str) -> Tuple[bool, Dict[str, List[str]]]:
    """Validate complete transport configuration"""
    manager = ConfigurationManager(config_root)

    all_valid = True
    all_errors = {}

    for scope in ConfigurationScope:
        try:
            config = manager.load_configuration(scope)
            is_valid, errors = manager.validate_configuration(scope, config)

            if not is_valid:
                all_valid = False
                all_errors[scope.value] = errors

        except Exception as e:
            all_valid = False
            all_errors[scope.value] = [str(e)]

    return all_valid, all_errors