#!/usr/bin/env python3
"""
TSM Advanced Transport Package
Header-Payload Splitting with Kanzi Compression and Steganographic Transport

This package provides sophisticated transport capabilities for TSM including:
- Header-payload splitting architecture
- Kanzi compression for 8-12:1 compression ratios
- DNS steganography for header transport
- HTTPS payload obfuscation
- QUANTUMGUARD quantum-resistant security
- Multi-channel coordination with resilience
- Real-time performance optimization

Coordinated by ARCHITECT + QUANTUMGUARD + OPTIMIZER agents
"""

from .advanced_transport_core import (
    MessageHeader,
    CompressedPayload,
    TSMTransportMessage,
    KanziCompressionEngine,
    DNSSteganographyTransport,
    HTTPSPayloadTransport,
    AdvancedTransportCore,
    DNSQuery,
    HTTPSRequest
)

from .quantum_guard_integration import (
    TransportSecurityContext,
    EncryptedTransportMessage,
    QuantumGuardTransportSecurity,
    YubiKeyTransportIntegration
)

from .multi_channel_coordinator import (
    ChannelType,
    TransportStrategy,
    ChannelHealth,
    TransportPlan,
    TransportResult,
    NetworkConditionMonitor,
    AdaptiveStrategySelector,
    MultiChannelCoordinator
)

__version__ = "1.0.0"
__author__ = "TSM Advanced Transport Team"

__all__ = [
    # Core transport components
    "MessageHeader",
    "CompressedPayload",
    "TSMTransportMessage",
    "KanziCompressionEngine",
    "DNSSteganographyTransport",
    "HTTPSPayloadTransport",
    "AdvancedTransportCore",
    "DNSQuery",
    "HTTPSRequest",

    # Security integration
    "TransportSecurityContext",
    "EncryptedTransportMessage",
    "QuantumGuardTransportSecurity",
    "YubiKeyTransportIntegration",

    # Multi-channel coordination
    "ChannelType",
    "TransportStrategy",
    "ChannelHealth",
    "TransportPlan",
    "TransportResult",
    "NetworkConditionMonitor",
    "AdaptiveStrategySelector",
    "MultiChannelCoordinator"
]