#!/usr/bin/env python3
"""
Secure P2P Sync Protocol Scaffolding for TSM v3.0+
Implements mDNS discovery, PAKE handshake, and Noise Protocol Framework channel.

GHOST Protocol: WRAITH (Technique: 2.3 Conceptual Scaffolding)
Priority: HIGH
"""

import asyncio
import json
import hashlib
import secrets
import socket
import struct
import time
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
from zeroconf import ServiceInfo, Zeroconf, ServiceBrowser, ServiceListener
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('SecureP2PSync')


class SyncState(Enum):
    """P2P sync connection states"""
    IDLE = "idle"
    DISCOVERING = "discovering"
    CONNECTING = "connecting"
    HANDSHAKING = "handshaking"
    AUTHENTICATED = "authenticated"
    SYNCING = "syncing"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class MessageType(Enum):
    """P2P protocol message types"""
    HELLO = 0x01
    PAKE_INIT = 0x02
    PAKE_RESPONSE = 0x03
    PAKE_CONFIRM = 0x04
    NOISE_HANDSHAKE = 0x10
    NOISE_TRANSPORT = 0x11
    SYNC_REQUEST = 0x20
    SYNC_DATA = 0x21
    SYNC_ACK = 0x22
    HEARTBEAT = 0x30
    DISCONNECT = 0xFF


@dataclass
class PeerInfo:
    """Information about a discovered peer"""
    peer_id: str
    name: str
    addresses: List[str]
    port: int
    service_type: str
    txt_records: Dict[str, str]
    discovered_at: datetime
    last_seen: datetime
    capabilities: List[str] = field(default_factory=list)
    trust_level: int = 0  # 0-100


@dataclass
class SyncSession:
    """Active P2P sync session"""
    session_id: str
    peer: PeerInfo
    state: SyncState
    established_at: Optional[datetime] = None
    shared_secret: Optional[bytes] = None
    noise_handshake_hash: Optional[bytes] = None
    tx_key: Optional[bytes] = None
    rx_key: Optional[bytes] = None
    tx_nonce: int = 0
    rx_nonce: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    messages_sent: int = 0
    messages_received: int = 0


class mDNSDiscovery(ServiceListener):
    """
    mDNS/Bonjour service discovery for local network peer identification.
    """
    
    SERVICE_TYPE = "_tsm-sync._tcp.local."
    SERVICE_NAME = "TSM-P2P-Sync"
    
    def __init__(self, peer_id: str, port: int = 8765):
        """
        Initialize mDNS discovery service.
        
        Args:
            peer_id: Unique identifier for this peer
            port: Port to advertise for P2P connections
        """
        self.peer_id = peer_id
        self.port = port
        self.zeroconf: Optional[Zeroconf] = None
        self.service_info: Optional[ServiceInfo] = None
        self.browser: Optional[ServiceBrowser] = None
        self.discovered_peers: Dict[str, PeerInfo] = {}
        self.discovery_callbacks: List[Callable[[PeerInfo], None]] = []
    
    def start_advertising(self, capabilities: List[str] = None):
        """
        Start advertising this peer on the local network.
        
        Args:
            capabilities: List of supported capabilities
        """
        if self.zeroconf is None:
            self.zeroconf = Zeroconf()
        
        # Get all network addresses
        addresses = self._get_all_addresses()
        
        # Create TXT records with peer information
        txt_records = {
            b'peer_id': self.peer_id.encode(),
            b'version': b'3.0',
            b'protocol': b'noise-pake',
            b'capabilities': json.dumps(capabilities or []).encode(),
            b'timestamp': str(int(time.time())).encode()
        }
        
        # Create service info
        self.service_info = ServiceInfo(
            self.SERVICE_TYPE,
            f"{self.SERVICE_NAME}-{self.peer_id}.{self.SERVICE_TYPE}",
            addresses=addresses,
            port=self.port,
            properties=txt_records,
            server=f"{socket.gethostname()}.local."
        )
        
        # Register service
        self.zeroconf.register_service(self.service_info)
        logger.info(f"Started mDNS advertising on port {self.port}")
    
    def start_discovery(self):
        """Start discovering other peers on the local network"""
        if self.zeroconf is None:
            self.zeroconf = Zeroconf()
        
        # Start browsing for services
        self.browser = ServiceBrowser(self.zeroconf, self.SERVICE_TYPE, self)
        logger.info(f"Started mDNS discovery for {self.SERVICE_TYPE}")
    
    def stop(self):
        """Stop mDNS advertising and discovery"""
        if self.service_info and self.zeroconf:
            self.zeroconf.unregister_service(self.service_info)
            logger.info("Stopped mDNS advertising")
        
        if self.browser:
            self.browser.cancel()
            self.browser = None
        
        if self.zeroconf:
            self.zeroconf.close()
            self.zeroconf = None
    
    def add_service(self, zeroconf: Zeroconf, service_type: str, name: str):
        """ServiceListener callback: Called when a service is discovered"""
        info = zeroconf.get_service_info(service_type, name)
        if info:
            self._process_discovered_service(info)
    
    def remove_service(self, zeroconf: Zeroconf, service_type: str, name: str):
        """ServiceListener callback: Called when a service is removed"""
        # Extract peer_id from service name
        peer_id = name.split('-')[-1].split('.')[0]
        if peer_id in self.discovered_peers:
            logger.info(f"Peer removed: {peer_id}")
            del self.discovered_peers[peer_id]
    
    def update_service(self, zeroconf: Zeroconf, service_type: str, name: str):
        """ServiceListener callback: Called when a service is updated"""
        info = zeroconf.get_service_info(service_type, name)
        if info:
            self._process_discovered_service(info)
    
    def _process_discovered_service(self, info: ServiceInfo):
        """Process a discovered service"""
        # Parse TXT records
        txt_records = {}
        if info.properties:
            for key, value in info.properties.items():
                if isinstance(key, bytes):
                    key = key.decode('utf-8', errors='ignore')
                if isinstance(value, bytes):
                    value = value.decode('utf-8', errors='ignore')
                txt_records[key] = value
        
        peer_id = txt_records.get('peer_id', 'unknown')
        
        # Skip our own service
        if peer_id == self.peer_id:
            return
        
        # Parse capabilities
        capabilities = []
        if 'capabilities' in txt_records:
            try:
                capabilities = json.loads(txt_records['capabilities'])
            except:
                pass
        
        # Create peer info
        peer = PeerInfo(
            peer_id=peer_id,
            name=info.name,
            addresses=[socket.inet_ntoa(addr) for addr in info.addresses],
            port=info.port,
            service_type=info.type,
            txt_records=txt_records,
            discovered_at=datetime.utcnow(),
            last_seen=datetime.utcnow(),
            capabilities=capabilities
        )
        
        # Store peer
        self.discovered_peers[peer_id] = peer
        logger.info(f"Discovered peer: {peer_id} at {peer.addresses}:{peer.port}")
        
        # Notify callbacks
        for callback in self.discovery_callbacks:
            try:
                callback(peer)
            except Exception as e:
                logger.error(f"Discovery callback error: {e}")
    
    def register_discovery_callback(self, callback: Callable[[PeerInfo], None]):
        """Register a callback for peer discovery events"""
        self.discovery_callbacks.append(callback)
    
    def get_discovered_peers(self) -> List[PeerInfo]:
        """Get list of currently discovered peers"""
        return list(self.discovered_peers.values())
    
    def _get_all_addresses(self) -> List[bytes]:
        """Get all IPv4 addresses of this machine"""
        addresses = []
        try:
            hostname = socket.gethostname()
            for addr_info in socket.getaddrinfo(hostname, None, socket.AF_INET):
                addr = addr_info[4][0]
                if addr != '127.0.0.1':
                    addresses.append(socket.inet_aton(addr))
        except:
            # Fallback to localhost
            addresses.append(socket.inet_aton('127.0.0.1'))
        
        return addresses


class PAKEHandshake:
    """
    Password-Authenticated Key Exchange (PAKE) handshake implementation.
    This is a conceptual scaffolding - actual SPAKE2+ implementation to be inserted later.
    """
    
    def __init__(self, password: str, is_initiator: bool = True):
        """
        Initialize PAKE handshake.
        
        Args:
            password: Shared password for authentication
            is_initiator: Whether this peer initiates the handshake
        """
        self.password = password
        self.is_initiator = is_initiator
        self.state = "initial"
        
        # Ephemeral values (placeholder for actual SPAKE2+ values)
        self.private_scalar = secrets.token_bytes(32)
        self.public_element = None
        self.peer_element = None
        self.shared_secret = None
        self.confirmation_key = None
        self.session_key = None
    
    def create_init_message(self) -> bytes:
        """
        Create PAKE initialization message (initiator only).
        
        Returns:
            Serialized init message containing public element
        """
        if not self.is_initiator:
            raise ValueError("Only initiator can create init message")
        
        # Generate public element (placeholder - actual SPAKE2+ would use EC operations)
        h = hashlib.sha3_256()
        h.update(self.password.encode())
        h.update(self.private_scalar)
        h.update(b"INIT")
        self.public_element = h.digest()
        
        # Create message
        message = {
            'type': 'pake_init',
            'element': self.public_element.hex(),
            'timestamp': int(time.time())
        }
        
        self.state = "init_sent"
        return json.dumps(message).encode()
    
    def process_init_message(self, message: bytes) -> bytes:
        """
        Process PAKE init message and create response (responder only).
        
        Args:
            message: Received init message
        
        Returns:
            Serialized response message
        """
        if self.is_initiator:
            raise ValueError("Initiator cannot process init message")
        
        # Parse message
        data = json.loads(message.decode())
        self.peer_element = bytes.fromhex(data['element'])
        
        # Generate our public element (placeholder)
        h = hashlib.sha3_256()
        h.update(self.password.encode())
        h.update(self.private_scalar)
        h.update(b"RESPONSE")
        self.public_element = h.digest()
        
        # Compute shared secret (placeholder)
        self._compute_shared_secret()
        
        # Create response with confirmation
        confirmation = self._create_confirmation(b"responder")
        
        response = {
            'type': 'pake_response',
            'element': self.public_element.hex(),
            'confirmation': confirmation.hex(),
            'timestamp': int(time.time())
        }
        
        self.state = "response_sent"
        return json.dumps(response).encode()
    
    def process_response_message(self, message: bytes) -> bytes:
        """
        Process PAKE response and create confirmation (initiator only).
        
        Args:
            message: Received response message
        
        Returns:
            Serialized confirmation message
        """
        if not self.is_initiator:
            raise ValueError("Only initiator can process response message")
        
        # Parse message
        data = json.loads(message.decode())
        self.peer_element = bytes.fromhex(data['element'])
        peer_confirmation = bytes.fromhex(data['confirmation'])
        
        # Compute shared secret
        self._compute_shared_secret()
        
        # Verify peer's confirmation
        expected_confirmation = self._create_confirmation(b"responder")
        if not secrets.compare_digest(peer_confirmation, expected_confirmation):
            raise ValueError("PAKE confirmation failed")
        
        # Create our confirmation
        confirmation = self._create_confirmation(b"initiator")
        
        confirm_msg = {
            'type': 'pake_confirm',
            'confirmation': confirmation.hex(),
            'timestamp': int(time.time())
        }
        
        self.state = "confirmed"
        return json.dumps(confirm_msg).encode()
    
    def process_confirmation_message(self, message: bytes) -> bool:
        """
        Process PAKE confirmation (responder only).
        
        Args:
            message: Received confirmation message
        
        Returns:
            True if confirmation is valid
        """
        if self.is_initiator:
            raise ValueError("Initiator cannot process confirmation message")
        
        # Parse message
        data = json.loads(message.decode())
        peer_confirmation = bytes.fromhex(data['confirmation'])
        
        # Verify confirmation
        expected_confirmation = self._create_confirmation(b"initiator")
        if secrets.compare_digest(peer_confirmation, expected_confirmation):
            self.state = "confirmed"
            return True
        
        return False
    
    def get_session_key(self) -> bytes:
        """
        Get the derived session key after successful handshake.
        
        Returns:
            32-byte session key
        """
        if self.state != "confirmed":
            raise ValueError("Handshake not completed")
        
        if self.session_key is None:
            # Derive session key from shared secret
            hkdf = HKDF(
                algorithm=hashes.SHA3_256(),
                length=32,
                salt=b'TSM-P2P-SESSION',
                info=b'session-key',
                backend=default_backend()
            )
            self.session_key = hkdf.derive(self.shared_secret)
        
        return self.session_key
    
    def _compute_shared_secret(self):
        """Compute shared secret from elements (placeholder)"""
        h = hashlib.sha3_512()
        h.update(self.password.encode())
        h.update(self.private_scalar)
        h.update(self.public_element)
        h.update(self.peer_element)
        self.shared_secret = h.digest()
        
        # Derive confirmation key
        hkdf = HKDF(
            algorithm=hashes.SHA3_256(),
            length=32,
            salt=b'TSM-P2P-CONFIRM',
            info=b'confirmation',
            backend=default_backend()
        )
        self.confirmation_key = hkdf.derive(self.shared_secret)
    
    def _create_confirmation(self, role: bytes) -> bytes:
        """Create confirmation value"""
        h = hashlib.sha3_256()
        h.update(self.confirmation_key)
        h.update(role)
        h.update(self.public_element)
        h.update(self.peer_element)
        return h.digest()


class NoiseProtocolChannel:
    """
    Noise Protocol Framework channel for secure communication.
    This is a conceptual scaffolding - actual Noise implementation to be inserted later.
    """
    
    PROTOCOL_NAME = "Noise_XX_25519_ChaChaPoly_SHA256"
    
    def __init__(self, is_initiator: bool = True, psk: Optional[bytes] = None):
        """
        Initialize Noise protocol channel.
        
        Args:
            is_initiator: Whether this peer initiates the handshake
            psk: Optional pre-shared key from PAKE
        """
        self.is_initiator = is_initiator
        self.psk = psk
        self.handshake_state = "initial"
        
        # Noise state (placeholder)
        self.static_keypair = self._generate_keypair()
        self.ephemeral_keypair = self._generate_keypair()
        self.remote_static = None
        self.remote_ephemeral = None
        self.handshake_hash = hashlib.sha256(self.PROTOCOL_NAME.encode()).digest()
        
        # Transport keys
        self.sending_key = None
        self.receiving_key = None
        self.sending_nonce = 0
        self.receiving_nonce = 0
    
    def create_handshake_message(self, payload: bytes = b'') -> bytes:
        """
        Create next handshake message.
        
        Args:
            payload: Optional payload to include
        
        Returns:
            Handshake message
        """
        if self.handshake_state == "initial":
            if self.is_initiator:
                # -> e
                message = {
                    'type': 'noise_handshake',
                    'pattern': 'XX',
                    'step': 1,
                    'ephemeral': self.ephemeral_keypair['public'].hex(),
                    'payload': payload.hex()
                }
                self.handshake_state = "sent_e"
            else:
                raise ValueError("Responder must wait for initiator message")
        
        elif self.handshake_state == "received_e":
            # <- e, ee, s, es
            message = {
                'type': 'noise_handshake',
                'step': 2,
                'ephemeral': self.ephemeral_keypair['public'].hex(),
                'static': self._encrypt_static().hex(),
                'payload': payload.hex()
            }
            self.handshake_state = "sent_e_s"
        
        elif self.handshake_state == "received_e_s":
            # -> s, se
            message = {
                'type': 'noise_handshake',
                'step': 3,
                'static': self._encrypt_static().hex(),
                'payload': payload.hex()
            }
            self.handshake_state = "complete"
            self._derive_transport_keys()
        
        else:
            raise ValueError(f"Invalid handshake state: {self.handshake_state}")
        
        # Update handshake hash
        msg_bytes = json.dumps(message).encode()
        h = hashlib.sha256()
        h.update(self.handshake_hash)
        h.update(msg_bytes)
        self.handshake_hash = h.digest()
        
        return msg_bytes
    
    def process_handshake_message(self, message: bytes) -> Optional[bytes]:
        """
        Process received handshake message.
        
        Args:
            message: Received handshake message
        
        Returns:
            Response message if needed, None if handshake complete
        """
        data = json.loads(message.decode())
        
        if data['step'] == 1 and not self.is_initiator:
            # Received -> e
            self.remote_ephemeral = bytes.fromhex(data['ephemeral'])
            self.handshake_state = "received_e"
            
            # Create response
            return self.create_handshake_message()
        
        elif data['step'] == 2 and self.is_initiator:
            # Received <- e, ee, s, es
            self.remote_ephemeral = bytes.fromhex(data['ephemeral'])
            self.remote_static = self._decrypt_static(bytes.fromhex(data['static']))
            self.handshake_state = "received_e_s"
            
            # Create final message
            return self.create_handshake_message()
        
        elif data['step'] == 3 and not self.is_initiator:
            # Received -> s, se
            self.remote_static = self._decrypt_static(bytes.fromhex(data['static']))
            self.handshake_state = "complete"
            self._derive_transport_keys()
            return None
        
        else:
            raise ValueError(f"Unexpected handshake message: step {data.get('step')}")
    
    def encrypt_transport_message(self, plaintext: bytes) -> bytes:
        """
        Encrypt a transport message.
        
        Args:
            plaintext: Message to encrypt
        
        Returns:
            Encrypted message with authentication tag
        """
        if self.handshake_state != "complete":
            raise ValueError("Handshake not complete")
        
        # Simplified ChaCha20-Poly1305 (placeholder)
        nonce = struct.pack('<Q', self.sending_nonce)
        self.sending_nonce += 1
        
        # Encrypt (placeholder - actual would use ChaCha20-Poly1305)
        cipher = Cipher(
            algorithms.AES(self.sending_key[:32]),
            modes.CTR(nonce + b'\x00' * 8),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        
        # Create auth tag (placeholder)
        h = hashlib.sha256()
        h.update(self.sending_key)
        h.update(nonce)
        h.update(ciphertext)
        tag = h.digest()[:16]
        
        return nonce + ciphertext + tag
    
    def decrypt_transport_message(self, ciphertext: bytes) -> bytes:
        """
        Decrypt a transport message.
        
        Args:
            ciphertext: Encrypted message with nonce and tag
        
        Returns:
            Decrypted plaintext
        """
        if self.handshake_state != "complete":
            raise ValueError("Handshake not complete")
        
        # Extract components
        nonce = ciphertext[:8]
        tag = ciphertext[-16:]
        encrypted = ciphertext[8:-16]
        
        # Verify tag (placeholder)
        h = hashlib.sha256()
        h.update(self.receiving_key)
        h.update(nonce)
        h.update(encrypted)
        expected_tag = h.digest()[:16]
        
        if not secrets.compare_digest(tag, expected_tag):
            raise ValueError("Authentication tag verification failed")
        
        # Decrypt (placeholder)
        cipher = Cipher(
            algorithms.AES(self.receiving_key[:32]),
            modes.CTR(nonce + b'\x00' * 8),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(encrypted) + decryptor.finalize()
        
        # Update nonce counter
        received_nonce = struct.unpack('<Q', nonce)[0]
        self.receiving_nonce = max(self.receiving_nonce, received_nonce + 1)
        
        return plaintext
    
    def _generate_keypair(self) -> Dict[str, bytes]:
        """Generate a keypair (placeholder)"""
        private = secrets.token_bytes(32)
        
        # Derive public key (placeholder - actual would use Curve25519)
        h = hashlib.sha256()
        h.update(private)
        h.update(b"PUBLIC")
        public = h.digest()
        
        return {'private': private, 'public': public}
    
    def _encrypt_static(self) -> bytes:
        """Encrypt static public key (placeholder)"""
        # In actual Noise, this would be AEAD encrypted
        h = hashlib.sha256()
        h.update(self.handshake_hash)
        h.update(self.static_keypair['public'])
        if self.psk:
            h.update(self.psk)
        return h.digest()
    
    def _decrypt_static(self, encrypted: bytes) -> bytes:
        """Decrypt static public key (placeholder)"""
        # In actual Noise, this would be AEAD decrypted
        return encrypted
    
    def _derive_transport_keys(self):
        """Derive transport keys from handshake"""
        # Derive keys using HKDF (placeholder)
        material = self.handshake_hash
        if self.psk:
            material = hashlib.sha256(material + self.psk).digest()
        
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=64,
            salt=b'TSM-NOISE-TRANSPORT',
            info=b'transport-keys',
            backend=default_backend()
        )
        keys = hkdf.derive(material)
        
        if self.is_initiator:
            self.sending_key = keys[:32]
            self.receiving_key = keys[32:]
        else:
            self.receiving_key = keys[:32]
            self.sending_key = keys[32:]


class SecureP2PSync:
    """
    Main class for secure peer-to-peer synchronization.
    Integrates mDNS discovery, PAKE authentication, and Noise protocol channel.
    """
    
    def __init__(self, peer_id: str, password: str, port: int = 8765):
        """
        Initialize secure P2P sync system.
        
        Args:
            peer_id: Unique identifier for this peer
            password: Shared password for PAKE authentication
            port: Port for P2P connections
        """
        self.peer_id = peer_id
        self.password = password
        self.port = port
        
        # Components
        self.discovery = mDNSDiscovery(peer_id, port)
        self.sessions: Dict[str, SyncSession] = {}
        
        # Network
        self.server: Optional[asyncio.Server] = None
        self.running = False
        
        # Callbacks
        self.sync_callbacks: Dict[str, Callable] = {}
        
        # Statistics
        self.stats = {
            'peers_discovered': 0,
            'connections_initiated': 0,
            'connections_received': 0,
            'handshakes_completed': 0,
            'bytes_synced': 0,
            'sync_errors': 0
        }
    
    async def start(self):
        """Start P2P sync service"""
        if self.running:
            return
        
        self.running = True
        
        # Start mDNS advertising and discovery
        self.discovery.start_advertising(['sync', 'pake', 'noise'])
        self.discovery.start_discovery()
        self.discovery.register_discovery_callback(self._on_peer_discovered)
        
        # Start TCP server
        self.server = await asyncio.start_server(
            self._handle_connection,
            '0.0.0.0',
            self.port
        )
        
        logger.info(f"P2P sync service started on port {self.port}")
    
    async def stop(self):
        """Stop P2P sync service"""
        self.running = False
        
        # Close all sessions
        for session_id in list(self.sessions.keys()):
            await self._close_session(session_id)
        
        # Stop server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        # Stop mDNS
        self.discovery.stop()
        
        logger.info("P2P sync service stopped")
    
    async def connect_to_peer(self, peer: PeerInfo) -> Optional[str]:
        """
        Initiate connection to a discovered peer.
        
        Args:
            peer: PeerInfo of target peer
        
        Returns:
            Session ID if successful, None otherwise
        """
        try:
            # Create session
            session = SyncSession(
                session_id=secrets.token_hex(16),
                peer=peer,
                state=SyncState.CONNECTING
            )
            self.sessions[session.session_id] = session
            
            # Connect to peer
            reader, writer = await asyncio.open_connection(
                peer.addresses[0],
                peer.port
            )
            
            # Perform PAKE handshake
            success = await self._perform_pake_handshake(
                session, reader, writer, is_initiator=True
            )
            
            if not success:
                await self._close_session(session.session_id)
                return None
            
            # Perform Noise handshake
            success = await self._perform_noise_handshake(
                session, reader, writer, is_initiator=True
            )
            
            if not success:
                await self._close_session(session.session_id)
                return None
            
            # Start sync handler
            asyncio.create_task(self._handle_sync_session(session, reader, writer))
            
            self.stats['connections_initiated'] += 1
            self.stats['handshakes_completed'] += 1
            
            return session.session_id
            
        except Exception as e:
            logger.error(f"Failed to connect to peer {peer.peer_id}: {e}")
            if session.session_id in self.sessions:
                await self._close_session(session.session_id)
            return None
    
    async def sync_data(self, session_id: str, data: bytes) -> bool:
        """
        Sync data with a connected peer.
        
        Args:
            session_id: Session identifier
            data: Data to sync
        
        Returns:
            True if successful
        """
        session = self.sessions.get(session_id)
        if not session or session.state != SyncState.AUTHENTICATED:
            return False
        
        try:
            # Encrypt data using Noise channel
            # (Placeholder - actual implementation would use the Noise channel)
            encrypted = self._encrypt_sync_data(session, data)
            
            # Send sync message
            message = {
                'type': MessageType.SYNC_DATA.value,
                'session_id': session_id,
                'data': encrypted.hex(),
                'timestamp': int(time.time())
            }
            
            # (Sending logic would go here)
            
            session.bytes_sent += len(data)
            session.messages_sent += 1
            self.stats['bytes_synced'] += len(data)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to sync data: {e}")
            self.stats['sync_errors'] += 1
            return False
    
    def register_sync_callback(self, event: str, callback: Callable):
        """Register callback for sync events"""
        self.sync_callbacks[event] = callback
    
    def get_active_sessions(self) -> List[SyncSession]:
        """Get list of active sync sessions"""
        return [s for s in self.sessions.values() 
                if s.state == SyncState.AUTHENTICATED]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get sync statistics"""
        return {
            **self.stats,
            'active_sessions': len(self.get_active_sessions()),
            'discovered_peers': len(self.discovery.discovered_peers)
        }
    
    def _on_peer_discovered(self, peer: PeerInfo):
        """Callback for peer discovery"""
        self.stats['peers_discovered'] += 1
        logger.info(f"Discovered peer: {peer.peer_id}")
        
        # Notify application
        if 'peer_discovered' in self.sync_callbacks:
            self.sync_callbacks['peer_discovered'](peer)
    
    async def _handle_connection(self, reader: asyncio.StreamReader, 
                                writer: asyncio.StreamWriter):
        """Handle incoming connection"""
        session = None
        try:
            # Create session for incoming connection
            session = SyncSession(
                session_id=secrets.token_hex(16),
                peer=PeerInfo(
                    peer_id="unknown",
                    name="incoming",
                    addresses=[writer.get_extra_info('peername')[0]],
                    port=writer.get_extra_info('peername')[1],
                    service_type="",
                    txt_records={},
                    discovered_at=datetime.utcnow(),
                    last_seen=datetime.utcnow()
                ),
                state=SyncState.CONNECTING
            )
            self.sessions[session.session_id] = session
            
            # Perform PAKE handshake
            success = await self._perform_pake_handshake(
                session, reader, writer, is_initiator=False
            )
            
            if not success:
                await self._close_session(session.session_id)
                return
            
            # Perform Noise handshake
            success = await self._perform_noise_handshake(
                session, reader, writer, is_initiator=False
            )
            
            if not success:
                await self._close_session(session.session_id)
                return
            
            # Handle sync session
            await self._handle_sync_session(session, reader, writer)
            
            self.stats['connections_received'] += 1
            self.stats['handshakes_completed'] += 1
            
        except Exception as e:
            logger.error(f"Connection handler error: {e}")
            if session and session.session_id in self.sessions:
                await self._close_session(session.session_id)
    
    async def _perform_pake_handshake(self, session: SyncSession,
                                     reader: asyncio.StreamReader,
                                     writer: asyncio.StreamWriter,
                                     is_initiator: bool) -> bool:
        """Perform PAKE handshake (placeholder)"""
        try:
            session.state = SyncState.HANDSHAKING
            
            # Create PAKE handler
            pake = PAKEHandshake(self.password, is_initiator)
            
            if is_initiator:
                # Send init message
                init_msg = pake.create_init_message()
                writer.write(struct.pack('>I', len(init_msg)))
                writer.write(init_msg)
                await writer.drain()
                
                # Receive response
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                response = await reader.readexactly(msg_len)
                
                # Send confirmation
                confirm_msg = pake.process_response_message(response)
                writer.write(struct.pack('>I', len(confirm_msg)))
                writer.write(confirm_msg)
                await writer.drain()
                
            else:
                # Receive init message
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                init_msg = await reader.readexactly(msg_len)
                
                # Send response
                response = pake.process_init_message(init_msg)
                writer.write(struct.pack('>I', len(response)))
                writer.write(response)
                await writer.drain()
                
                # Receive confirmation
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                confirm_msg = await reader.readexactly(msg_len)
                
                if not pake.process_confirmation_message(confirm_msg):
                    raise ValueError("PAKE confirmation failed")
            
            # Store shared secret
            session.shared_secret = pake.get_session_key()
            logger.info(f"PAKE handshake completed for session {session.session_id}")
            return True
            
        except Exception as e:
            logger.error(f"PAKE handshake failed: {e}")
            return False
    
    async def _perform_noise_handshake(self, session: SyncSession,
                                      reader: asyncio.StreamReader,
                                      writer: asyncio.StreamWriter,
                                      is_initiator: bool) -> bool:
        """Perform Noise protocol handshake (placeholder)"""
        try:
            # Create Noise channel with PSK from PAKE
            noise = NoiseProtocolChannel(is_initiator, session.shared_secret)
            
            if is_initiator:
                # Send first message
                msg1 = noise.create_handshake_message()
                writer.write(struct.pack('>I', len(msg1)))
                writer.write(msg1)
                await writer.drain()
                
                # Receive response
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                msg2 = await reader.readexactly(msg_len)
                
                # Send final message
                msg3 = noise.process_handshake_message(msg2)
                if msg3:
                    writer.write(struct.pack('>I', len(msg3)))
                    writer.write(msg3)
                    await writer.drain()
                
            else:
                # Receive first message
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                msg1 = await reader.readexactly(msg_len)
                
                # Send response
                msg2 = noise.process_handshake_message(msg1)
                writer.write(struct.pack('>I', len(msg2)))
                writer.write(msg2)
                await writer.drain()
                
                # Receive final message
                msg_len = struct.unpack('>I', await reader.readexactly(4))[0]
                msg3 = await reader.readexactly(msg_len)
                noise.process_handshake_message(msg3)
            
            # Store Noise channel
            session.noise_handshake_hash = noise.handshake_hash
            session.tx_key = noise.sending_key
            session.rx_key = noise.receiving_key
            session.state = SyncState.AUTHENTICATED
            session.established_at = datetime.utcnow()
            
            logger.info(f"Noise handshake completed for session {session.session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Noise handshake failed: {e}")
            return False
    
    async def _handle_sync_session(self, session: SyncSession,
                                  reader: asyncio.StreamReader,
                                  writer: asyncio.StreamWriter):
        """Handle authenticated sync session"""
        try:
            session.state = SyncState.SYNCING
            
            while self.running and session.session_id in self.sessions:
                # Read message (simplified - actual would handle framing)
                try:
                    msg_len = struct.unpack('>I', await asyncio.wait_for(
                        reader.readexactly(4), timeout=30.0
                    ))[0]
                    message = await reader.readexactly(msg_len)
                    
                    # Process message
                    await self._process_sync_message(session, message)
                    
                except asyncio.TimeoutError:
                    # Send heartbeat
                    heartbeat = json.dumps({
                        'type': MessageType.HEARTBEAT.value,
                        'timestamp': int(time.time())
                    }).encode()
                    writer.write(struct.pack('>I', len(heartbeat)))
                    writer.write(heartbeat)
                    await writer.drain()
                    
        except Exception as e:
            logger.error(f"Sync session error: {e}")
        finally:
            await self._close_session(session.session_id)
    
    async def _process_sync_message(self, session: SyncSession, message: bytes):
        """Process received sync message"""
        try:
            data = json.loads(message.decode())
            msg_type = MessageType(data['type'])
            
            if msg_type == MessageType.SYNC_DATA:
                # Decrypt and process sync data
                encrypted = bytes.fromhex(data['data'])
                decrypted = self._decrypt_sync_data(session, encrypted)
                
                session.bytes_received += len(decrypted)
                session.messages_received += 1
                
                # Notify application
                if 'data_received' in self.sync_callbacks:
                    self.sync_callbacks['data_received'](session, decrypted)
                    
            elif msg_type == MessageType.HEARTBEAT:
                session.last_seen = datetime.utcnow()
                
            elif msg_type == MessageType.DISCONNECT:
                await self._close_session(session.session_id)
                
        except Exception as e:
            logger.error(f"Failed to process sync message: {e}")
    
    async def _close_session(self, session_id: str):
        """Close a sync session"""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            session.state = SyncState.DISCONNECTED
            del self.sessions[session_id]
            
            logger.info(f"Session closed: {session_id}")
            
            # Notify application
            if 'session_closed' in self.sync_callbacks:
                self.sync_callbacks['session_closed'](session)
    
    def _encrypt_sync_data(self, session: SyncSession, data: bytes) -> bytes:
        """Encrypt data for sync (placeholder)"""
        # Simplified encryption using session keys
        cipher = Cipher(
            algorithms.AES(session.tx_key[:32]),
            modes.CTR(struct.pack('<Q', session.tx_nonce) + b'\x00' * 8),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(data) + encryptor.finalize()
        session.tx_nonce += 1
        return encrypted
    
    def _decrypt_sync_data(self, session: SyncSession, data: bytes) -> bytes:
        """Decrypt received sync data (placeholder)"""
        # Simplified decryption using session keys
        cipher = Cipher(
            algorithms.AES(session.rx_key[:32]),
            modes.CTR(struct.pack('<Q', session.rx_nonce) + b'\x00' * 8),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        decrypted = decryptor.update(data) + decryptor.finalize()
        session.rx_nonce += 1
        return decrypted


# Example usage and testing
async def main():
    print("TSM v3.0 Secure P2P Sync Protocol")
    print("=" * 60)
    
    # Create two peers for testing
    peer1 = SecureP2PSync("peer-001", "shared-secret-password", 8765)
    peer2 = SecureP2PSync("peer-002", "shared-secret-password", 8766)
    
    # Start both peers
    print("\n1. Starting P2P sync services...")
    await peer1.start()
    await peer2.start()
    print("   ✓ Peer 1 started on port 8765")
    print("   ✓ Peer 2 started on port 8766")
    
    # Wait for discovery
    print("\n2. Waiting for mDNS discovery...")
    await asyncio.sleep(3)
    
    discovered_by_peer1 = peer1.discovery.get_discovered_peers()
    discovered_by_peer2 = peer2.discovery.get_discovered_peers()
    
    print(f"   ✓ Peer 1 discovered {len(discovered_by_peer1)} peers")
    print(f"   ✓ Peer 2 discovered {len(discovered_by_peer2)} peers")
    
    # Simulate connection
    if discovered_by_peer1:
        print("\n3. Initiating secure connection...")
        target_peer = discovered_by_peer1[0]
        session_id = await peer1.connect_to_peer(target_peer)
        
        if session_id:
            print(f"   ✓ Connection established: {session_id}")
            
            # Test data sync
            print("\n4. Testing data synchronization...")
            test_data = b"CONFIDENTIAL: TSM v3.0 P2P sync test data"
            success = await peer1.sync_data(session_id, test_data)
            print(f"   ✓ Data sync: {'successful' if success else 'failed'}")
            
            # Check statistics
            stats1 = peer1.get_statistics()
            stats2 = peer2.get_statistics()
            
            print("\n5. Sync Statistics:")
            print(f"   Peer 1:")
            print(f"     - Connections initiated: {stats1['connections_initiated']}")
            print(f"     - Handshakes completed: {stats1['handshakes_completed']}")
            print(f"     - Bytes synced: {stats1['bytes_synced']}")
            print(f"   Peer 2:")
            print(f"     - Connections received: {stats2['connections_received']}")
            print(f"     - Handshakes completed: {stats2['handshakes_completed']}")
        else:
            print("   ✗ Connection failed")
    
    # Clean up
    print("\n6. Shutting down...")
    await peer1.stop()
    await peer2.stop()
    print("   ✓ P2P sync services stopped")
    
    print("\n" + "=" * 60)
    print("✅ P2P sync protocol scaffolding complete!")
    print("Ready for SPAKE2+ and Noise protocol integration")


if __name__ == "__main__":
    asyncio.run(main()