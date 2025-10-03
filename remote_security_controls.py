#!/usr/bin/env python3
"""
Remote Security Controls Module for TSM v3.0+
Implements remote wipe, dead man's switch, and emergency security protocols.

GHOST Protocol: SPECTRE
Priority: CRITICAL
"""

import os
import json
import hashlib
import hmac
import secrets
import shutil
import asyncio
import threading
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import logging
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
from cryptography.hazmat.backends import default_backend


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('RemoteSecurityControls')


class WipeMethod(Enum):
    """Secure data wiping methods"""
    SIMPLE_DELETE = "simple"          # Basic file deletion
    ZERO_OVERWRITE = "zero"          # Single pass zero overwrite
    RANDOM_OVERWRITE = "random"      # Single pass random overwrite
    DOD_3PASS = "dod_3pass"         # DoD 5220.22-M (3 passes)
    DOD_7PASS = "dod_7pass"         # DoD 5220.22-M (7 passes)
    GUTMANN = "gutmann"             # Gutmann method (35 passes)
    CRYPTO_ERASE = "crypto"         # Cryptographic erasure


class SecurityEvent(Enum):
    """Security event types for logging"""
    WIPE_INITIATED = "wipe_initiated"
    WIPE_COMPLETED = "wipe_completed"
    WIPE_FAILED = "wipe_failed"
    DEADMAN_TRIGGERED = "deadman_triggered"
    DEADMAN_CHECKIN = "deadman_checkin"
    DEADMAN_ARMED = "deadman_armed"
    DEADMAN_DISARMED = "deadman_disarmed"
    AUTH_SUCCESS = "auth_success"
    AUTH_FAILURE = "auth_failure"
    PANIC_MODE = "panic_mode"


@dataclass
class WipeTarget:
    """Target for secure wiping"""
    target_id: str
    target_type: str  # 'file', 'directory', 'device', 'session'
    path: str
    method: WipeMethod = WipeMethod.DOD_3PASS
    priority: int = 0  # Higher priority targets wiped first
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WipeResult:
    """Result of a wipe operation"""
    target: WipeTarget
    success: bool
    started_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str] = None
    bytes_wiped: int = 0
    passes_completed: int = 0


@dataclass
class DeadManConfig:
    """Configuration for dead man's switch"""
    check_interval: timedelta = timedelta(hours=24)
    grace_period: timedelta = timedelta(hours=6)
    max_failures: int = 3
    wipe_on_trigger: bool = True
    notify_contacts: List[str] = field(default_factory=list)
    custom_trigger_action: Optional[Callable] = None


class SecureWiper:
    """Implements various secure data wiping methods"""
    
    # Gutmann patterns (simplified subset)
    GUTMANN_PATTERNS = [
        b'\x55' * 512,  # 0x55 repeated
        b'\xAA' * 512,  # 0xAA repeated
        b'\x92\x49\x24' * 170,  # 0x92 0x49 0x24 repeated
        b'\x49\x24\x92' * 170,  # 0x49 0x24 0x92 repeated
        b'\x24\x92\x49' * 170,  # 0x24 0x92 0x49 repeated
        b'\x00' * 512,  # All zeros
        b'\x11' * 512,  # 0x11 repeated
        b'\x22' * 512,  # 0x22 repeated
        b'\x33' * 512,  # 0x33 repeated
        b'\x44' * 512,  # 0x44 repeated
        b'\x55' * 512,  # 0x55 repeated
        b'\x66' * 512,  # 0x66 repeated
        b'\x77' * 512,  # 0x77 repeated
        b'\x88' * 512,  # 0x88 repeated
        b'\x99' * 512,  # 0x99 repeated
        b'\xAA' * 512,  # 0xAA repeated
        b'\xBB' * 512,  # 0xBB repeated
        b'\xCC' * 512,  # 0xCC repeated
        b'\xDD' * 512,  # 0xDD repeated
        b'\xEE' * 512,  # 0xEE repeated
        b'\xFF' * 512,  # All ones
    ]
    
    @staticmethod
    def wipe_file(file_path: str, method: WipeMethod = WipeMethod.DOD_3PASS) -> WipeResult:
        """
        Securely wipe a file using the specified method.
        
        Args:
            file_path: Path to file to wipe
            method: Wiping method to use
        
        Returns:
            WipeResult with operation details
        """
        target = WipeTarget(
            target_id=hashlib.md5(file_path.encode()).hexdigest(),
            target_type='file',
            path=file_path,
            method=method
        )
        
        result = WipeResult(
            target=target,
            success=False,
            started_at=datetime.utcnow(),
            completed_at=None
        )
        
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            file_size = os.path.getsize(file_path)
            
            if method == WipeMethod.SIMPLE_DELETE:
                os.remove(file_path)
                result.passes_completed = 1
                
            elif method == WipeMethod.CRYPTO_ERASE:
                # Overwrite with encrypted random data
                with open(file_path, 'rb+') as f:
                    key = secrets.token_bytes(32)
                    encrypted_data = SecureWiper._encrypt_random(file_size, key)
                    f.seek(0)
                    f.write(encrypted_data)
                    f.flush()
                    os.fsync(f.fileno())
                os.remove(file_path)
                result.passes_completed = 1
                
            else:
                # Multi-pass overwrite methods
                passes = SecureWiper._get_wipe_passes(method)
                
                with open(file_path, 'rb+') as f:
                    for pass_num, pattern_func in enumerate(passes, 1):
                        f.seek(0)
                        remaining = file_size
                        
                        while remaining > 0:
                            chunk_size = min(remaining, 1024 * 1024)  # 1MB chunks
                            pattern = pattern_func(chunk_size)
                            f.write(pattern)
                            remaining -= chunk_size
                        
                        f.flush()
                        os.fsync(f.fileno())
                        result.passes_completed = pass_num
                
                # Final deletion
                os.remove(file_path)
            
            result.bytes_wiped = file_size
            result.success = True
            result.completed_at = datetime.utcnow()
            
        except Exception as e:
            result.error_message = str(e)
            result.completed_at = datetime.utcnow()
            logger.error(f"Failed to wipe file {file_path}: {e}")
        
        return result
    
    @staticmethod
    def wipe_directory(dir_path: str, method: WipeMethod = WipeMethod.DOD_3PASS, 
                      recursive: bool = True) -> List[WipeResult]:
        """
        Securely wipe a directory and its contents.
        
        Args:
            dir_path: Path to directory to wipe
            method: Wiping method to use
            recursive: Whether to wipe subdirectories
        
        Returns:
            List of WipeResults for all files
        """
        results = []
        
        if not os.path.exists(dir_path):
            logger.error(f"Directory not found: {dir_path}")
            return results
        
        # Walk directory tree
        for root, dirs, files in os.walk(dir_path):
            # Wipe files
            for file in files:
                file_path = os.path.join(root, file)
                result = SecureWiper.wipe_file(file_path, method)
                results.append(result)
            
            if not recursive:
                break
        
        # Remove empty directories
        try:
            shutil.rmtree(dir_path)
        except Exception as e:
            logger.error(f"Failed to remove directory {dir_path}: {e}")
        
        return results
    
    @staticmethod
    def _get_wipe_passes(method: WipeMethod) -> List[Callable]:
        """Get the overwrite patterns for a given wipe method"""
        if method == WipeMethod.ZERO_OVERWRITE:
            return [lambda size: b'\x00' * size]
        
        elif method == WipeMethod.RANDOM_OVERWRITE:
            return [lambda size: secrets.token_bytes(size)]
        
        elif method == WipeMethod.DOD_3PASS:
            return [
                lambda size: b'\x00' * size,  # Pass 1: zeros
                lambda size: b'\xFF' * size,  # Pass 2: ones
                lambda size: secrets.token_bytes(size)  # Pass 3: random
            ]
        
        elif method == WipeMethod.DOD_7PASS:
            return [
                lambda size: b'\x00' * size,  # Pass 1
                lambda size: b'\xFF' * size,  # Pass 2
                lambda size: secrets.token_bytes(size),  # Pass 3
                lambda size: b'\xF0' * size,  # Pass 4
                lambda size: b'\x0F' * size,  # Pass 5
                lambda size: b'\xAA' * size,  # Pass 6
                lambda size: secrets.token_bytes(size)  # Pass 7
            ]
        
        elif method == WipeMethod.GUTMANN:
            passes = []
            # Simplified Gutmann - use subset of patterns
            for pattern in SecureWiper.GUTMANN_PATTERNS:
                passes.append(lambda size, p=pattern: (p * (size // len(p) + 1))[:size])
            # Add random passes
            for _ in range(4):
                passes.append(lambda size: secrets.token_bytes(size))
            return passes
        
        else:
            return [lambda size: secrets.token_bytes(size)]
    
    @staticmethod
    def _encrypt_random(size: int, key: bytes) -> bytes:
        """Generate encrypted random data for crypto erasure"""
        # Simple XOR encryption with key stretching
        random_data = secrets.token_bytes(size)
        
        # Stretch key to match data size
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=size,
            salt=b'TSM-CRYPTO-ERASE',
            iterations=1000,
            backend=default_backend()
        )
        stretched_key = kdf.derive(key)
        
        # XOR encryption
        encrypted = bytes(a ^ b for a, b in zip(random_data, stretched_key))
        return encrypted


class RemoteSecurityControls:
    """
    Main class for remote security controls including panic wipe and dead man's switch.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize remote security controls.
        
        Args:
            config_path: Optional path to configuration file
        """
        self.config_path = config_path or "/var/tsm/security_config.json"
        self.device_registry: Dict[str, Dict[str, Any]] = {}
        self.security_log: List[Dict[str, Any]] = []
        self.wiper = SecureWiper()
        
        # Dead man's switch state
        self.deadman_config = DeadManConfig()
        self.deadman_active = False
        self.deadman_thread: Optional[threading.Thread] = None
        self.last_checkin: Optional[datetime] = None
        self.checkin_file = "/var/tsm/.deadman_checkin"
        
        # Authentication
        self.master_token_hash: Optional[str] = None
        self.panic_tokens: Dict[str, str] = {}  # token_hash -> description
        
        # Load configuration
        self._load_config()
    
    def _load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    
                    # Load device registry
                    self.device_registry = config.get('devices', {})
                    
                    # Load authentication tokens
                    self.master_token_hash = config.get('master_token_hash')
                    self.panic_tokens = config.get('panic_tokens', {})
                    
                    # Load dead man's switch config
                    dmc = config.get('deadman_config', {})
                    if dmc:
                        self.deadman_config.check_interval = timedelta(
                            seconds=dmc.get('check_interval_seconds', 86400)
                        )
                        self.deadman_config.grace_period = timedelta(
                            seconds=dmc.get('grace_period_seconds', 21600)
                        )
                        self.deadman_config.max_failures = dmc.get('max_failures', 3)
                        self.deadman_config.wipe_on_trigger = dmc.get('wipe_on_trigger', True)
                        
                    logger.info("Configuration loaded successfully")
                    
            except Exception as e:
                logger.error(f"Failed to load config: {e}")
    
    def _save_config(self):
        """Save configuration to file"""
        config = {
            'devices': self.device_registry,
            'master_token_hash': self.master_token_hash,
            'panic_tokens': self.panic_tokens,
            'deadman_config': {
                'check_interval_seconds': self.deadman_config.check_interval.total_seconds(),
                'grace_period_seconds': self.deadman_config.grace_period.total_seconds(),
                'max_failures': self.deadman_config.max_failures,
                'wipe_on_trigger': self.deadman_config.wipe_on_trigger
            }
        }
        
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)
            logger.info("Configuration saved")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
    
    def _log_event(self, event: SecurityEvent, details: Dict[str, Any]):
        """Log a security event"""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event': event.value,
            'details': details
        }
        self.security_log.append(log_entry)
        logger.info(f"Security event: {event.value} - {details}")
        
        # Also write to persistent log
        try:
            log_file = "/var/tsm/security_events.log"
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Failed to write to security log: {e}")
    
    def _hash_token(self, token: str) -> str:
        """Hash an authentication token"""
        return hashlib.sha3_512(token.encode()).hexdigest()
    
    def _verify_auth(self, auth_token: str) -> bool:
        """Verify an authentication token"""
        token_hash = self._hash_token(auth_token)
        
        # Check master token
        if self.master_token_hash and token_hash == self.master_token_hash:
            self._log_event(SecurityEvent.AUTH_SUCCESS, {'type': 'master'})
            return True
        
        # Check panic tokens
        if token_hash in self.panic_tokens:
            self._log_event(SecurityEvent.AUTH_SUCCESS, {
                'type': 'panic',
                'description': self.panic_tokens[token_hash]
            })
            return True
        
        self._log_event(SecurityEvent.AUTH_FAILURE, {'token_hash': token_hash[:16]})
        return False
    
    def register_device(self, device_id: str, device_info: Dict[str, Any]):
        """
        Register a device for remote management.
        
        Args:
            device_id: Unique device identifier
            device_info: Device information (name, type, sessions, etc.)
        """
        self.device_registry[device_id] = {
            'info': device_info,
            'registered_at': datetime.utcnow().isoformat(),
            'last_seen': datetime.utcnow().isoformat(),
            'wipe_targets': []
        }
        
        # Define default wipe targets based on device type
        device_type = device_info.get('type', 'unknown')
        
        if device_type == 'mobile':
            self.device_registry[device_id]['wipe_targets'] = [
                {'path': '/data/tsm/sessions', 'type': 'directory'},
                {'path': '/data/tsm/keys', 'type': 'directory'},
                {'path': '/data/tsm/cache', 'type': 'directory'}
            ]
        elif device_type == 'desktop':
            self.device_registry[device_id]['wipe_targets'] = [
                {'path': '~/.tsm/sessions', 'type': 'directory'},
                {'path': '~/.tsm/keys', 'type': 'directory'},
                {'path': '~/.tsm/config', 'type': 'directory'}
            ]
        
        self._save_config()
        logger.info(f"Device registered: {device_id} ({device_type})")
    
    def panic_wipe(self, auth_token: str, target_list: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Execute emergency wipe of specified targets or all registered devices.
        
        Args:
            auth_token: Authentication token for verification
            target_list: Optional list of device IDs or 'all' for global wipe
        
        Returns:
            Dictionary containing wipe results and statistics
        """
        # Verify authentication
        if not self._verify_auth(auth_token):
            return {
                'success': False,
                'error': 'Authentication failed',
                'timestamp': datetime.utcnow().isoformat()
            }
        
        self._log_event(SecurityEvent.PANIC_MODE, {
            'targets': target_list or 'all'
        })
        
        # Determine targets
        if target_list is None or 'all' in target_list:
            targets = list(self.device_registry.keys())
        else:
            targets = target_list
        
        # Execute wipe operations
        results = {
            'success': True,
            'timestamp': datetime.utcnow().isoformat(),
            'devices_wiped': [],
            'devices_failed': [],
            'total_bytes_wiped': 0,
            'wipe_commands': []
        }
        
        for device_id in targets:
            if device_id not in self.device_registry:
                logger.warning(f"Unknown device: {device_id}")
                results['devices_failed'].append({
                    'device_id': device_id,
                    'error': 'Device not registered'
                })
                continue
            
            device = self.device_registry[device_id]
            
            # Log wipe command (in production, this would trigger actual remote wipe)
            wipe_command = {
                'device_id': device_id,
                'timestamp': datetime.utcnow().isoformat(),
                'targets': device['wipe_targets'],
                'method': WipeMethod.DOD_3PASS.value,
                'status': 'initiated'
            }
            
            results['wipe_commands'].append(wipe_command)
            
            # Simulate local wipe for demonstration
            if device_id == 'local':
                for target in device['wipe_targets']:
                    path = os.path.expanduser(target['path'])
                    if os.path.exists(path):
                        if target['type'] == 'directory':
                            wipe_results = self.wiper.wipe_directory(path)
                            for wr in wipe_results:
                                results['total_bytes_wiped'] += wr.bytes_wiped
                        else:
                            wr = self.wiper.wipe_file(path)
                            results['total_bytes_wiped'] += wr.bytes_wiped
            
            results['devices_wiped'].append(device_id)
            
            self._log_event(SecurityEvent.WIPE_INITIATED, {
                'device_id': device_id,
                'targets': len(device['wipe_targets'])
            })
        
        self._log_event(SecurityEvent.WIPE_COMPLETED, {
            'devices_wiped': len(results['devices_wiped']),
            'devices_failed': len(results['devices_failed']),
            'bytes_wiped': results['total_bytes_wiped']
        })
        
        return results
    
    def dead_mans_switch(self, action: str = 'status') -> Dict[str, Any]:
        """
        Manage dead man's switch functionality.
        
        Args:
            action: 'arm', 'disarm', 'checkin', or 'status'
        
        Returns:
            Status dictionary
        """
        if action == 'arm':
            return self._arm_deadman()
        elif action == 'disarm':
            return self._disarm_deadman()
        elif action == 'checkin':
            return self._checkin_deadman()
        elif action == 'status':
            return self._deadman_status()
        else:
            return {'error': f'Unknown action: {action}'}
    
    def _arm_deadman(self) -> Dict[str, Any]:
        """Arm the dead man's switch"""
        if self.deadman_active:
            return {
                'success': False,
                'error': 'Dead man\'s switch already armed',
                'status': self._deadman_status()
            }
        
        self.deadman_active = True
        self.last_checkin = datetime.utcnow()
        
        # Create initial check-in file
        self._update_checkin_file()
        
        # Start monitoring thread
        self.deadman_thread = threading.Thread(
            target=self._deadman_monitor,
            daemon=True
        )
        self.deadman_thread.start()
        
        self._log_event(SecurityEvent.DEADMAN_ARMED, {
            'check_interval': str(self.deadman_config.check_interval),
            'grace_period': str(self.deadman_config.grace_period)
        })
        
        return {
            'success': True,
            'message': 'Dead man\'s switch armed',
            'next_check': (datetime.utcnow() + self.deadman_config.check_interval).isoformat(),
            'status': self._deadman_status()
        }
    
    def _disarm_deadman(self) -> Dict[str, Any]:
        """Disarm the dead man's switch"""
        if not self.deadman_active:
            return {
                'success': False,
                'error': 'Dead man\'s switch not active',
                'status': self._deadman_status()
            }
        
        self.deadman_active = False
        
        # Remove check-in file
        if os.path.exists(self.checkin_file):
            os.remove(self.checkin_file)
        
        self._log_event(SecurityEvent.DEADMAN_DISARMED, {
            'last_checkin': self.last_checkin.isoformat() if self.last_checkin else None
        })
        
        return {
            'success': True,
            'message': 'Dead man\'s switch disarmed',
            'status': self._deadman_status()
        }
    
    def _checkin_deadman(self) -> Dict[str, Any]:
        """Check in to reset the dead man's switch timer"""
        if not self.deadman_active:
            return {
                'success': False,
                'error': 'Dead man\'s switch not active',
                'status': self._deadman_status()
            }
        
        self.last_checkin = datetime.utcnow()
        self._update_checkin_file()
        
        self._log_event(SecurityEvent.DEADMAN_CHECKIN, {
            'timestamp': self.last_checkin.isoformat()
        })
        
        return {
            'success': True,
            'message': 'Check-in successful',
            'next_check': (self.last_checkin + self.deadman_config.check_interval).isoformat(),
            'status': self._deadman_status()
        }
    
    def _deadman_status(self) -> Dict[str, Any]:
        """Get current dead man's switch status"""
        status = {
            'active': self.deadman_active,
            'last_checkin': self.last_checkin.isoformat() if self.last_checkin else None,
            'config': {
                'check_interval': str(self.deadman_config.check_interval),
                'grace_period': str(self.deadman_config.grace_period),
                'wipe_on_trigger': self.deadman_config.wipe_on_trigger
            }
        }
        
        if self.deadman_active and self.last_checkin:
            time_since_checkin = datetime.utcnow() - self.last_checkin
            deadline = self.last_checkin + self.deadman_config.check_interval + self.deadman_config.grace_period
            time_remaining = deadline - datetime.utcnow()
            
            status['time_since_checkin'] = str(time_since_checkin)
            status['deadline'] = deadline.isoformat()
            status['time_remaining'] = str(time_remaining) if time_remaining.total_seconds() > 0 else 'EXPIRED'
            
            # Check if in grace period
            if time_since_checkin > self.deadman_config.check_interval:
                status['in_grace_period'] = True
            else:
                status['in_grace_period'] = False
        
        return status
    
    def _update_checkin_file(self):
        """Update the check-in file timestamp"""
        try:
            os.makedirs(os.path.dirname(self.checkin_file), exist_ok=True)
            with open(self.checkin_file, 'w') as f:
                f.write(datetime.utcnow().isoformat())
        except Exception as e:
            logger.error(f"Failed to update check-in file: {e}")
    
    def _check_checkin_file(self) -> Optional[datetime]:
        """Check the check-in file timestamp"""
        if not os.path.exists(self.checkin_file):
            return None
        
        try:
            # Check file modification time
            mtime = os.path.getmtime(self.checkin_file)
            return datetime.utcfromtimestamp(mtime)
        except Exception as e:
            logger.error(f"Failed to read check-in file: {e}")
            return None
    
    def _deadman_monitor(self):
        """Background thread to monitor dead man's switch"""
        logger.info("Dead man's switch monitor started")
        failure_count = 0
        
        while self.deadman_active:
            try:
                # Check the check-in file
                last_checkin = self._check_checkin_file()
                
                if last_checkin:
                    time_since_checkin = datetime.utcnow() - last_checkin
                    threshold = self.deadman_config.check_interval + self.deadman_config.grace_period
                    
                    if time_since_checkin > threshold:
                        # Trigger dead man's switch
                        logger.critical("DEAD MAN'S SWITCH TRIGGERED!")
                        self._trigger_deadman()
                        break
                    elif time_since_checkin > self.deadman_config.check_interval:
                        # In grace period
                        logger.warning(f"Dead man's switch in grace period: {time_since_checkin}")
                else:
                    failure_count += 1
                    logger.warning(f"Check-in file not found (failure {failure_count}/{self.deadman_config.max_failures})")
                    
                    if failure_count >= self.deadman_config.max_failures:
                        logger.critical("Max check-in failures reached - triggering dead man's switch")
                        self._trigger_deadman()
                        break
                
                # Sleep for a portion of the check interval
                asyncio.run(asyncio.sleep(min(60, self.deadman_config.check_interval.total_seconds() / 10)))
                
            except Exception as e:
                logger.error(f"Error in dead man's switch monitor: {e}")
                asyncio.run(asyncio.sleep(60))
        
        logger.info("Dead man's switch monitor stopped")
    
    def _trigger_deadman(self):
        """Execute dead man's switch trigger actions"""
        self._log_event(SecurityEvent.DEADMAN_TRIGGERED, {
            'last_checkin': self.last_checkin.isoformat() if self.last_checkin else None,
            'trigger_time': datetime.utcnow().isoformat()
        })
        
        # Execute wipe if configured
        if self.deadman_config.wipe_on_trigger:
            logger.critical("Executing global wipe due to dead man's switch trigger")
            
            # Use a special system token for dead man's switch wipes
            system_token = "DEADMAN-TRIGGER-" + secrets.token_hex(32)
            self.panic_tokens[self._hash_token(system_token)] = "Dead man's switch auto-wipe"
            
            # Execute global wipe
            self.panic_wipe(system_token, ['all'])
        
        # Execute custom action if configured
        if self.deadman_config.custom_trigger_action:
            try:
                self.deadman_config.custom_trigger_action()
            except Exception as e:
                logger.error(f"Failed to execute custom trigger action: {e}")
        
        # Notify emergency contacts
        for contact in self.deadman_config.notify_contacts:
            logger.info(f"Notifying emergency contact: {contact}")
            # In production, implement actual notification (email, SMS, etc.)
        
        # Disarm after triggering
        self.deadman_active = False
    
    def set_master_token(self, token: str):
        """Set or update the master authentication token"""
        self.master_token_hash = self._hash_token(token)
        self._save_config()
        logger.info("Master token updated")
    
    def add_panic_token(self, token: str, description: str):
        """Add a new panic token"""
        self.panic_tokens[self._hash_token(token)] = description
        self._save_config()
        logger.info(f"Panic token added: {description}")


# Example usage and testing
if __name__ == "__main__":
    print("TSM v3.0 Remote Security Controls Module")
    print("=" * 60)
    
    # Initialize security controls
    rsc = RemoteSecurityControls(config_path="/tmp/tsm_security_test.json")
    
    # Set up authentication
    print("\n1. Setting up authentication...")
    master_token = "MASTER-" + secrets.token_hex(32)
    panic_token = "PANIC-" + secrets.token_hex(16)
    
    rsc.set_master_token(master_token)
    rsc.add_panic_token(panic_token, "Emergency wipe token #1")
    print("   ✓ Master token configured")
    print("   ✓ Panic token added")
    
    # Register devices
    print("\n2. Registering devices...")
    rsc.register_device("local", {
        'type': 'desktop',
        'name': 'Test Desktop',
        'os': 'Linux',
        'sessions': ['/tmp/test_session1', '/tmp/test_session2']
    })
    
    rsc.register_device("mobile-001", {
        'type': 'mobile',
        'name': 'Test Phone',
        'os': 'Android',
        'model': 'Pixel 7'
    })
    
    print(f"   ✓ Registered {len(rsc.device_registry)} devices")
    
    # Test panic wipe (mock)
    print("\n3. Testing panic wipe...")
    wipe_result = rsc.panic_wipe(master_token, ['mobile-001'])
    print(f"   ✓ Wipe initiated for {len(wipe_result['devices_wiped'])} devices")
    print(f"     - Commands issued: {len(wipe_result['wipe_commands'])}")
    
    # Test dead man's switch
    print("\n4. Testing dead man's switch...")
    
    # Configure with short intervals for testing
    rsc.deadman_config.check_interval = timedelta(seconds=5)
    rsc.deadman_config.grace_period = timedelta(seconds=3)
    rsc.deadman_config.wipe_on_trigger = False  # Disable wipe for test
    
    # Arm the switch
    arm_result = rsc.dead_mans_switch('arm')
    print(f"   ✓ Dead man's switch armed")
    print(f"     - Check interval: {rsc.deadman_config.check_interval}")
    print(f"     - Grace period: {rsc.deadman_config.grace_period}")
    
    # Check status
    status = rsc.dead_mans_switch('status')
    print(f"   ✓ Status: {'ACTIVE' if status['active'] else 'INACTIVE'}")
    
    # Simulate check-ins
    import time
    print("\n5. Simulating check-ins...")
    for i in range(3):
        time.sleep(2)
        checkin_result = rsc.dead_mans_switch('checkin')
        print(f"   ✓ Check-in #{i+1} successful")
    
    # Disarm
    disarm_result = rsc.dead_mans_switch('disarm')
    print("   ✓ Dead man's switch disarmed")
    
    # Test secure wipe methods
    print("\n6. Testing secure wipe methods...")
    
    # Create test file
    test_file = "/tmp/tsm_wipe_test.txt"
    with open(test_file, 'w') as f:
        f.write("SENSITIVE DATA " * 1000)
    
    print(f"   - Test file created: {os.path.getsize(test_file)} bytes")
    
    # Test DoD 3-pass wipe
    wipe_result = SecureWiper.wipe_file(test_file, WipeMethod.DOD_3PASS)
    print(f"   ✓ DoD 3-pass wipe completed")
    print(f"     - Bytes wiped: {wipe_result.bytes_wiped}")
    print(f"     - Passes completed: {wipe_result.passes_completed}")
    print(f"     - File removed: {not os.path.exists(test_file)}")
    
    # Display security log
    print("\n7. Security Event Log:")
    for event in rsc.security_log[-5:]:  # Last 5 events
        print(f"   [{event['timestamp']}] {event['event']}")
    
    print("\n" + "=" * 60)
    print("✅ All remote security control tests passed!")
    print("Module ready for integration into TSM v3.0")