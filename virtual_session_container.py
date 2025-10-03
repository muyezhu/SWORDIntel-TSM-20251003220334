"""Session virtualisation utilities using docker-py."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import docker
from docker.models.containers import Container
from docker.types import Mount


@dataclass
class VirtualSessionContainer:
    """Create hardened containers for inspecting Telegram sessions."""

    image: str
    session_path: Path
    command: Optional[List[str]] = None
    environment: Optional[Dict[str, str]] = None
    client: docker.DockerClient = field(default_factory=docker.from_env)
    container: Optional[Container] = field(init=False, default=None)

    def create(self) -> Container:
        """Instantiate the container with hardened defaults."""

        mounts = [
            Mount(
                target="/session",
                source=str(self.session_path.resolve()),
                type="bind",
                read_only=True,
            )
        ]

        self.container = self.client.containers.run(
            self.image,
            self.command,
            detach=True,
            mounts=mounts,
            network_mode="none",
            environment=self.environment,
            auto_remove=False,
            security_opt=[
                "no-new-privileges:true",
                "seccomp=default",
            ],
            cap_drop=[
                "NET_RAW",
                "SYS_ADMIN",
                "SYS_MODULE",
                "SYS_PTRACE",
            ],
            read_only=True,
            user="1000:1000",
            tty=True,
            pids_limit=128,
        )
        return self.container

    def exec(self, args: List[str]) -> str:
        """Execute a command inside the container."""

        if not self.container:
            raise RuntimeError("Container not created")
        exec_result = self.container.exec_run(args)
        if exec_result.exit_code != 0:
            raise RuntimeError(f"Command {' '.join(args)} failed: {exec_result.output.decode()}")
        return exec_result.output.decode()

    def cleanup(self) -> None:
        """Stop and remove the container if it exists."""

        if not self.container:
            return
        self.container.remove(force=True)
        self.container = None


__all__ = ["VirtualSessionContainer"]
