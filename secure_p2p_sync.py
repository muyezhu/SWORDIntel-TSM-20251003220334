"""Async scaffolding for secure peer-to-peer session synchronisation."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

try:
    from zeroconf import IPVersion, ServiceBrowser, ServiceInfo, Zeroconf
except ImportError:  # pragma: no cover - import guard
    IPVersion = ServiceBrowser = ServiceInfo = Zeroconf = None  # type: ignore


_LOGGER = logging.getLogger(__name__)


DiscoveryCallback = Callable[[str, Dict[str, str]], None]


@dataclass
class SecureP2PSync:
    """Conceptual scaffolding for the SecureP2PSync service.

    The class focuses on peer discovery and high-level orchestration while
    leaving space for cryptographic handshakes (PAKE, Noise) to be
    implemented by dedicated specialists.
    """

    service_type: str = "_tsm-sync._tcp.local."
    port: int = 8787
    metadata: Dict[str, str] = field(default_factory=dict)
    on_peer_found: Optional[DiscoveryCallback] = None
    on_peer_lost: Optional[DiscoveryCallback] = None

    def __post_init__(self) -> None:
        if Zeroconf is None or ServiceInfo is None or ServiceBrowser is None or IPVersion is None:
            raise RuntimeError("zeroconf package is required for SecureP2PSync")
        self._loop = asyncio.get_event_loop()
        self._zeroconf = Zeroconf(ip_version=IPVersion.All)
        self._browser: Optional[ServiceBrowser] = None
        self._service_name: Optional[str] = None
        self._discovered_peers: Dict[str, Dict[str, str]] = {}
        self._discovery_lock = asyncio.Lock()

    async def start(self) -> None:
        """Publish the local service and start discovering peers."""

        await self._register_service()
        self._browser = ServiceBrowser(
            self._zeroconf,
            self.service_type,
            handlers=[self._on_service_state_change],
        )
        _LOGGER.info("SecureP2PSync discovery started for %s", self.service_type)

    async def stop(self) -> None:
        """Stop discovery and unregister the local service."""

        if self._browser:
            self._browser.cancel()
            self._browser = None
        await self._unregister_service()
        await self._loop.run_in_executor(None, self._zeroconf.close)
        _LOGGER.info("SecureP2PSync discovery stopped")

    async def perform_pake_handshake(self, peer_id: str) -> bytes:
        """Placeholder for a PAKE handshake (e.g., SPAKE2+).

        Args:
            peer_id: Identifier of the peer selected for synchronisation.

        Returns:
            Derived shared keying material once implemented.
        """

        raise NotImplementedError("PAKE handshake to be implemented in a future iteration")

    async def establish_noise_channel(self, peer_id: str, handshake_secret: bytes) -> None:
        """Placeholder for establishing a Noise Protocol Framework channel."""

        raise NotImplementedError("Noise channel establishment to be implemented in a future iteration")

    async def _register_service(self) -> None:
        """Announce the local peer over mDNS."""

        info = ServiceInfo(
            type_=self.service_type,
            name=f"TSM Sync {self.port}.{self.service_type}",
            addresses=[],
            port=self.port,
            properties={k: v.encode() for k, v in self.metadata.items()},
        )
        self._service_name = info.name
        await self._loop.run_in_executor(None, self._zeroconf.register_service, info)

    async def _unregister_service(self) -> None:
        """Remove the local mDNS advertisement."""

        if not self._service_name:
            return
        info = ServiceInfo(type_=self.service_type, name=self._service_name)
        await self._loop.run_in_executor(None, self._zeroconf.unregister_service, info)
        self._service_name = None

    def _on_service_state_change(self, zeroconf: Zeroconf, service_type: str, name: str, state_change: str) -> None:
        """Callback invoked by :class:`ServiceBrowser` when peer state changes."""

        if state_change == "Added":
            self._loop.create_task(self._handle_service_found(name))
        elif state_change == "Removed":
            self._loop.create_task(self._handle_service_lost(name))

    async def _handle_service_found(self, name: str) -> None:
        info = await self._loop.run_in_executor(None, self._zeroconf.get_service_info, self.service_type, name)
        if not info:
            return

        metadata = {k.decode(): v.decode() for k, v in info.properties.items()}
        async with self._discovery_lock:
            self._discovered_peers[name] = metadata
        _LOGGER.debug("Discovered peer %s with metadata %s", name, metadata)
        if self.on_peer_found:
            self.on_peer_found(name, metadata)

    async def _handle_service_lost(self, name: str) -> None:
        async with self._discovery_lock:
            metadata = self._discovered_peers.pop(name, {})
        _LOGGER.debug("Lost peer %s", name)
        if self.on_peer_lost:
            self.on_peer_lost(name, metadata)

    async def list_peers(self) -> List[str]:
        """Return a snapshot of currently discovered peers."""

        async with self._discovery_lock:
            return list(self._discovered_peers.keys())


__all__ = ["SecureP2PSync"]
