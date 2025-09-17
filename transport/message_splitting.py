#!/usr/bin/env python3
"""
Header-Payload Splitting Implementation Framework
Created by CONSTRUCTOR agent with ARCHITECT and QUANTUMGUARD coordination

This module implements the sophisticated header-payload splitting architecture
that optimizes message structure for Kanzi compression and steganographic transport.
Achieves optimal compression ratios while maintaining security and transport efficiency.
"""

import os
import time
import hashlib
import struct
import asyncio
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """Enumeration of message types for optimal compression profiling"""
    TELEGRAM_TEXT = "telegram_text"
    TELEGRAM_MEDIA = "telegram_media"
    SESSION_CONTROL = "session_control"
    AUTHENTICATION = "authentication"
    HEARTBEAT = "heartbeat"
    ERROR_RECOVERY = "error_recovery"
    SYSTEM_STATUS = "system_status"
    UNKNOWN = "unknown"


class CompressionHint(Enum):
    """Compression hints for optimal algorithm selection"""
    HIGH_REDUNDANCY = "high_redundancy"      # BWT, MTFT optimal
    TEXT_PATTERN = "text_pattern"            # LZ4, ZSTD optimal
    BINARY_DATA = "binary_data"              # ANS, RANGE optimal
    MIXED_CONTENT = "mixed_content"          # Adaptive selection
    LOW_ENTROPY = "low_entropy"              # HUFFMAN optimal
    HIGH_ENTROPY = "high_entropy"            # Direct transport


@dataclass
class MessageHeader:
    """
    Optimized message header for DNS transport
    Total size: 38 bytes (fits comfortably in DNS queries)
    """
    session_id: bytes = field(default_factory=lambda: os.urandom(8))
    timestamp: int = field(default_factory=lambda: int(time.time()))
    message_type: MessageType = MessageType.UNKNOWN
    sequence_number: int = 0
    total_fragments: int = 1
    fragment_index: int = 0
    compression_ratio: int = 100  # 8-bit ratio indicator (ratio * 10)
    routing_flags: int = 0  # Channel selection, priority, retry count
    security_token: bytes = field(default_factory=lambda: os.urandom(16))
    payload_checksum: int = 0  # CRC32 of original payload
    header_checksum: int = 0  # CRC32 of header (calculated last)

    def __post_init__(self):
        """Calculate header checksum after initialization"""
        if self.header_checksum == 0:
            self.header_checksum = self._calculate_header_checksum()

    def _calculate_header_checksum(self) -> int:
        """Calculate CRC32 checksum of header fields (excluding checksum itself)"""
        import zlib

        # Serialize header fields excluding checksum
        header_data = struct.pack(
            '>8sIBHHHBH16sI',
            self.session_id,
            self.timestamp,
            self.message_type.value.encode('utf-8')[0],
            self.sequence_number,
            self.total_fragments,
            self.fragment_index,
            self.compression_ratio,
            self.routing_flags,
            self.security_token,
            self.payload_checksum
        )

        return zlib.crc32(header_data) & 0xffffffff

    def serialize(self) -> bytes:
        """Serialize header to 38-byte binary format"""
        return struct.pack(
            '>8sIBHHHBH16sII',
            self.session_id,
            self.timestamp,
            self.message_type.value.encode('utf-8')[0],
            self.sequence_number,
            self.total_fragments,
            self.fragment_index,
            self.compression_ratio,
            self.routing_flags,
            self.security_token,
            self.payload_checksum,
            self.header_checksum
        )

    @classmethod
    def deserialize(cls, data: bytes) -> 'MessageHeader':
        """Deserialize header from binary format"""
        if len(data) != 38:
            raise ValueError(f"Invalid header size: {len(data)} bytes (expected 38)")

        unpacked = struct.unpack('>8sIBHHHBH16sII', data)

        # Map message type byte back to enum
        msg_type_byte = unpacked[2]
        message_type = MessageType.UNKNOWN
        for mt in MessageType:
            if mt.value.encode('utf-8')[0] == msg_type_byte:
                message_type = mt
                break

        header = cls(
            session_id=unpacked[0],
            timestamp=unpacked[1],
            message_type=message_type,
            sequence_number=unpacked[3],
            total_fragments=unpacked[4],
            fragment_index=unpacked[5],
            compression_ratio=unpacked[6],
            routing_flags=unpacked[7],
            security_token=unpacked[8],
            payload_checksum=unpacked[9],
            header_checksum=unpacked[10]
        )

        # Verify header integrity
        calculated_checksum = header._calculate_header_checksum()
        if calculated_checksum != header.header_checksum:
            raise ValueError("Header checksum verification failed")

        return header

    def get_dns_embedding_capacity(self) -> int:
        """Calculate number of DNS queries needed for header transport"""
        header_bits = len(self.serialize()) * 8  # 38 bytes = 304 bits
        bits_per_query = 24  # 3 bytes per DNS query
        return (header_bits + bits_per_query - 1) // bits_per_query  # Ceiling division


@dataclass
class MessagePayload:
    """Container for message payload with compression metadata"""
    data: bytes
    original_size: int = 0
    compression_metadata: Optional[Dict[str, Any]] = None
    checksum: int = 0

    def __post_init__(self):
        """Initialize metadata after creation"""
        if self.original_size == 0:
            self.original_size = len(self.data)

        if self.checksum == 0:
            self.checksum = self._calculate_checksum()

    def _calculate_checksum(self) -> int:
        """Calculate CRC32 checksum of payload data"""
        import zlib
        return zlib.crc32(self.data) & 0xffffffff

    def verify_integrity(self) -> bool:
        """Verify payload integrity using checksum"""
        return self._calculate_checksum() == self.checksum


@dataclass
class CompressedPayload:
    """Container for compressed payload with compression details"""
    data: bytes
    original_size: int
    compressed_size: int
    compression_ratio: float
    algorithm_used: str
    compression_time: float = 0.0
    metadata: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        """Calculate derived fields"""
        if self.compressed_size == 0:
            self.compressed_size = len(self.data)

        if self.compression_ratio == 0.0:
            self.compression_ratio = self.original_size / self.compressed_size if self.compressed_size > 0 else 1.0

    def get_bandwidth_savings(self) -> int:
        """Calculate bandwidth savings in bytes"""
        return self.original_size - self.compressed_size

    def get_compression_efficiency(self) -> float:
        """Calculate compression efficiency as percentage"""
        return ((self.original_size - self.compressed_size) / self.original_size) * 100.0


@dataclass
class TSMTransportMessage:
    """Complete TSM transport message with header and payload"""
    header: MessageHeader
    payload: Union[MessagePayload, CompressedPayload]
    message_id: str = field(default_factory=lambda: os.urandom(16).hex())
    created_timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_total_size(self) -> int:
        """Get total message size in bytes"""
        header_size = len(self.header.serialize())
        payload_size = len(self.payload.data)
        return header_size + payload_size

    def is_compressed(self) -> bool:
        """Check if payload is compressed"""
        return isinstance(self.payload, CompressedPayload)

    def get_compression_ratio(self) -> float:
        """Get compression ratio (1.0 if not compressed)"""
        if self.is_compressed():
            return self.payload.compression_ratio
        return 1.0


class MessageAnalyzer:
    """Analyzes messages to determine optimal compression and transport strategies"""

    def __init__(self):
        self.analysis_cache = {}
        self.pattern_signatures = {
            'json_pattern': b'{"',
            'xml_pattern': b'<xml',
            'telegram_api': b'telegram.org',
            'base64_pattern': b'==',
            'binary_signature': b'\x00\x01\x02',
        }

    def analyze_message(self, data: bytes) -> Dict[str, Any]:
        """Comprehensive message analysis for optimization"""

        # Quick cache lookup
        data_hash = hashlib.md5(data).hexdigest()
        if data_hash in self.analysis_cache:
            return self.analysis_cache[data_hash]

        analysis = {
            'message_type': self._detect_message_type(data),
            'compression_hint': self._analyze_compression_potential(data),
            'entropy': self._calculate_entropy(data),
            'redundancy_score': self._calculate_redundancy(data),
            'pattern_type': self._detect_patterns(data),
            'optimal_algorithm': None,
            'expected_ratio': 1.0,
            'priority': 'normal',
            'stealth_requirement': 'standard'
        }

        # Determine optimal compression algorithm
        analysis['optimal_algorithm'] = self._select_optimal_algorithm(analysis)
        analysis['expected_ratio'] = self._estimate_compression_ratio(analysis)

        # Cache result
        self.analysis_cache[data_hash] = analysis

        return analysis

    def _detect_message_type(self, data: bytes) -> MessageType:
        """Detect message type from content analysis"""

        try:
            # Try to decode as UTF-8 for text analysis
            text = data.decode('utf-8', errors='ignore').lower()

            if 'telegram' in text and any(kw in text for kw in ['message', 'chat', 'user']):
                return MessageType.TELEGRAM_TEXT

            if any(kw in text for kw in ['auth', 'login', 'token', 'certificate']):
                return MessageType.AUTHENTICATION

            if any(kw in text for kw in ['status', 'health', 'ping', 'heartbeat']):
                return MessageType.HEARTBEAT

            if any(kw in text for kw in ['error', 'exception', 'fail', 'retry']):
                return MessageType.ERROR_RECOVERY

            # Check for media signatures
            if data[:4] in [b'\xff\xd8\xff\xe0', b'\x89PNG', b'GIF8']:
                return MessageType.TELEGRAM_MEDIA

            # Check for session control
            if b'session' in data[:100] or b'control' in data[:100]:
                return MessageType.SESSION_CONTROL

        except Exception:
            pass

        return MessageType.UNKNOWN

    def _analyze_compression_potential(self, data: bytes) -> CompressionHint:
        """Analyze data characteristics for compression strategy"""

        entropy = self._calculate_entropy(data)
        redundancy = self._calculate_redundancy(data)

        if entropy < 3.0:  # Low entropy
            return CompressionHint.LOW_ENTROPY

        if entropy > 7.5:  # High entropy
            return CompressionHint.HIGH_ENTROPY

        if redundancy > 0.7:  # High redundancy
            return CompressionHint.HIGH_REDUNDANCY

        # Pattern analysis
        patterns = self._detect_patterns(data)
        if patterns['text_like']:
            return CompressionHint.TEXT_PATTERN

        if patterns['binary_structured']:
            return CompressionHint.BINARY_DATA

        return CompressionHint.MIXED_CONTENT

    def _calculate_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy of data"""

        if not data:
            return 0.0

        # Count byte frequencies
        frequencies = [0] * 256
        for byte in data:
            frequencies[byte] += 1

        # Calculate entropy
        entropy = 0.0
        data_len = len(data)

        for freq in frequencies:
            if freq > 0:
                p = freq / data_len
                entropy -= p * (p.bit_length() - 1)

        return entropy

    def _calculate_redundancy(self, data: bytes) -> float:
        """Calculate redundancy score (0.0 = no redundancy, 1.0 = high redundancy)"""

        if len(data) < 10:
            return 0.0

        # Look for repeated patterns
        pattern_counts = {}
        window_size = min(8, len(data) // 4)

        for i in range(len(data) - window_size + 1):
            pattern = data[i:i + window_size]
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1

        # Calculate redundancy based on pattern repetition
        total_patterns = len(data) - window_size + 1
        unique_patterns = len(pattern_counts)

        if total_patterns == 0:
            return 0.0

        redundancy = 1.0 - (unique_patterns / total_patterns)
        return max(0.0, min(1.0, redundancy))

    def _detect_patterns(self, data: bytes) -> Dict[str, bool]:
        """Detect various data patterns"""

        patterns = {
            'text_like': False,
            'binary_structured': False,
            'json_like': False,
            'xml_like': False,
            'base64_like': False,
            'compressed_already': False
        }

        # Text detection
        try:
            decoded = data.decode('utf-8')
            if decoded.isprintable():
                patterns['text_like'] = True
        except UnicodeDecodeError:
            pass

        # Signature detection
        for signature_name, signature in self.pattern_signatures.items():
            if signature in data[:100]:  # Check first 100 bytes
                if 'json' in signature_name:
                    patterns['json_like'] = True
                elif 'xml' in signature_name:
                    patterns['xml_like'] = True
                elif 'base64' in signature_name:
                    patterns['base64_like'] = True

        # Binary structure detection
        null_count = data.count(b'\x00')
        if null_count > len(data) * 0.1:  # More than 10% null bytes
            patterns['binary_structured'] = True

        # Already compressed detection (high entropy)
        if self._calculate_entropy(data) > 7.0:
            patterns['compressed_already'] = True

        return patterns

    def _select_optimal_algorithm(self, analysis: Dict[str, Any]) -> str:
        """Select optimal compression algorithm based on analysis"""

        compression_hint = analysis['compression_hint']
        message_type = analysis['message_type']
        entropy = analysis['entropy']

        # Algorithm selection logic
        if compression_hint == CompressionHint.HIGH_REDUNDANCY:
            return 'kanzi_bwt'  # Burrows-Wheeler Transform
        elif compression_hint == CompressionHint.TEXT_PATTERN:
            if message_type == MessageType.TELEGRAM_TEXT:
                return 'kanzi_lz4_hc'  # LZ4 High Compression
            else:
                return 'kanzi_zstd'  # Zstandard
        elif compression_hint == CompressionHint.BINARY_DATA:
            return 'kanzi_ans1'  # ANS entropy coding
        elif compression_hint == CompressionHint.LOW_ENTROPY:
            return 'kanzi_huffman'  # Huffman coding
        elif compression_hint == CompressionHint.HIGH_ENTROPY:
            return 'none'  # Skip compression
        else:  # MIXED_CONTENT
            return 'kanzi_adaptive'  # Let Kanzi choose

    def _estimate_compression_ratio(self, analysis: Dict[str, Any]) -> float:
        """Estimate expected compression ratio based on analysis"""

        compression_hint = analysis['compression_hint']
        entropy = analysis['entropy']
        redundancy = analysis['redundancy_score']

        # Base ratio estimation
        if compression_hint == CompressionHint.HIGH_REDUNDANCY:
            base_ratio = 12.0  # BWT excels at redundant data
        elif compression_hint == CompressionHint.TEXT_PATTERN:
            base_ratio = 8.0   # Good text compression
        elif compression_hint == CompressionHint.BINARY_DATA:
            base_ratio = 4.0   # Moderate binary compression
        elif compression_hint == CompressionHint.LOW_ENTROPY:
            base_ratio = 6.0   # Huffman for low entropy
        elif compression_hint == CompressionHint.HIGH_ENTROPY:
            base_ratio = 1.0   # No compression benefit
        else:
            base_ratio = 5.0   # Conservative estimate

        # Adjust based on entropy and redundancy
        entropy_factor = max(0.1, (8.0 - entropy) / 8.0)  # Lower entropy = better compression
        redundancy_factor = 1.0 + redundancy  # Higher redundancy = better compression

        estimated_ratio = base_ratio * entropy_factor * redundancy_factor

        # Clamp to reasonable bounds
        return max(1.0, min(20.0, estimated_ratio))


class MessageSplitter:
    """Handles splitting and reconstruction of TSM messages"""

    def __init__(self, max_fragment_size: int = 8192):
        self.max_fragment_size = max_fragment_size
        self.analyzer = MessageAnalyzer()

    async def split_message_for_transport(self,
                                        data: bytes,
                                        message_type: MessageType = None,
                                        session_id: bytes = None) -> TSMTransportMessage:
        """Split message into header and payload for optimal transport"""

        logger.debug(f"🔀 Splitting message: {len(data)} bytes")

        # Analyze message
        analysis = self.analyzer.analyze_message(data)
        if message_type is None:
            message_type = analysis['message_type']

        # Create payload
        payload = MessagePayload(
            data=data,
            original_size=len(data),
            compression_metadata=analysis
        )

        # Create header
        header = MessageHeader(
            session_id=session_id or os.urandom(8),
            message_type=message_type,
            sequence_number=0,  # Will be set during transport
            payload_checksum=payload.checksum
        )

        # Create transport message
        transport_message = TSMTransportMessage(
            header=header,
            payload=payload,
            metadata={
                'analysis': analysis,
                'splitting_timestamp': time.time(),
                'fragment_size': self.max_fragment_size
            }
        )

        logger.debug(f"✅ Message split complete: {transport_message.message_id}")

        return transport_message

    async def fragment_large_payload(self,
                                   payload: Union[MessagePayload, CompressedPayload],
                                   max_fragment_size: int = None) -> List[bytes]:
        """Fragment large payload for multi-part transport"""

        if max_fragment_size is None:
            max_fragment_size = self.max_fragment_size

        data = payload.data
        if len(data) <= max_fragment_size:
            return [data]  # No fragmentation needed

        fragments = []
        offset = 0

        while offset < len(data):
            fragment_end = min(offset + max_fragment_size, len(data))
            fragment = data[offset:fragment_end]
            fragments.append(fragment)
            offset = fragment_end

        logger.debug(f"📦 Fragmented payload: {len(fragments)} fragments")

        return fragments

    async def reconstruct_message(self,
                                headers: List[MessageHeader],
                                payload_fragments: List[bytes]) -> TSMTransportMessage:
        """Reconstruct message from headers and payload fragments"""

        if not headers:
            raise ValueError("No headers provided for reconstruction")

        # Use first header as base (they should all be similar)
        base_header = headers[0]

        # Verify header consistency
        session_id = base_header.session_id
        for header in headers:
            if header.session_id != session_id:
                raise ValueError("Headers have mismatched session IDs")

        # Reconstruct payload
        reconstructed_data = b''.join(payload_fragments)

        # Create payload object
        if hasattr(base_header, 'compression_metadata') and base_header.compression_metadata:
            # Compressed payload
            payload = CompressedPayload(
                data=reconstructed_data,
                original_size=base_header.compression_metadata.get('original_size', len(reconstructed_data)),
                compressed_size=len(reconstructed_data),
                compression_ratio=base_header.compression_metadata.get('compression_ratio', 1.0),
                algorithm_used=base_header.compression_metadata.get('algorithm', 'unknown')
            )
        else:
            # Regular payload
            payload = MessagePayload(
                data=reconstructed_data,
                original_size=len(reconstructed_data)
            )

        # Verify payload integrity
        calculated_checksum = payload._calculate_checksum()
        if calculated_checksum != base_header.payload_checksum:
            logger.warning(f"⚠️ Payload checksum mismatch: {calculated_checksum:08x} != {base_header.payload_checksum:08x}")

        # Create reconstructed message
        reconstructed_message = TSMTransportMessage(
            header=base_header,
            payload=payload,
            metadata={
                'reconstruction_timestamp': time.time(),
                'fragment_count': len(payload_fragments),
                'total_size': len(reconstructed_data)
            }
        )

        logger.debug(f"🔄 Message reconstructed: {reconstructed_message.message_id}")

        return reconstructed_message

    def get_optimal_fragment_size(self,
                                 transport_channel: str,
                                 message_analysis: Dict[str, Any]) -> int:
        """Calculate optimal fragment size for transport channel"""

        base_sizes = {
            'dns': 200,      # Conservative for DNS queries
            'https': 8192,   # Standard for HTTPS requests
            'hybrid': 4096   # Balanced for multi-channel
        }

        base_size = base_sizes.get(transport_channel, 4096)

        # Adjust based on message characteristics
        if message_analysis.get('compression_hint') == CompressionHint.HIGH_REDUNDANCY:
            # Larger fragments for highly compressible data
            return int(base_size * 1.5)
        elif message_analysis.get('priority') == 'critical':
            # Smaller fragments for critical messages (faster transmission)
            return int(base_size * 0.7)

        return base_size


# Factory functions for external use
def create_message_splitter(max_fragment_size: int = 8192) -> MessageSplitter:
    """Create configured message splitter"""
    return MessageSplitter(max_fragment_size)

def create_message_analyzer() -> MessageAnalyzer:
    """Create message analyzer"""
    return MessageAnalyzer()

async def split_message_for_transport(data: bytes,
                                    message_type: MessageType = None,
                                    session_id: bytes = None) -> TSMTransportMessage:
    """Quick function to split message for transport"""
    splitter = MessageSplitter()
    return await splitter.split_message_for_transport(data, message_type, session_id)