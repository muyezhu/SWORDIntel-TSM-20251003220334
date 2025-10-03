"""Remote wipe and dead man's switch prototype logic."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List

_LOGGER = logging.getLogger(__name__)


@dataclass
class RemoteSecurityControls:
    """Prototype implementation for remote wipe orchestration."""

    expected_token: str
    device_registry: Dict[str, List[str]] = field(default_factory=dict)

    def panic_wipe(self, auth_token: str, targets: List[str]) -> None:
        """Log wipe commands against the in-memory registry."""

        if auth_token != self.expected_token:
            raise PermissionError("Invalid authentication token")
        if not targets:
            raise ValueError("targets list cannot be empty")

        timestamp = int(time.time())
        for device in targets:
            actions = self.device_registry.setdefault(device, [])
            action = f"wipe:{timestamp}"
            actions.append(action)
            _LOGGER.info("Queued panic wipe for %%s at %%s", device, timestamp)

    def dead_mans_switch(
        self,
        check_in_file: Path,
        threshold_seconds: int,
        trigger: Callable[[List[str]], None],
        monitored_devices: List[str],
    ) -> None:
        """Trigger global wipe if the check-in file is stale."""

        if threshold_seconds <= 0:
            raise ValueError("threshold_seconds must be positive")
        if not check_in_file.exists():
            _LOGGER.warning("Check-in file %%s missing; triggering fail-safe", check_in_file)
            trigger(monitored_devices)
            return

        mtime = int(check_in_file.stat().st_mtime)
        now = int(time.time())
        if now - mtime > threshold_seconds:
            _LOGGER.warning(
                "Check-in threshold exceeded (now=%%s, mtime=%%s, threshold=%%s); triggering wipe",
                now,
                mtime,
                threshold_seconds,
            )
            trigger(monitored_devices)


__all__ = ["RemoteSecurityControls"]
