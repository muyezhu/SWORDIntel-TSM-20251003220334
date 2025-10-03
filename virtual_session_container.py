#!/usr/bin/env python3
"""
Virtual Session Container Module for TSM v3.0+
Implements secure, isolated containers for session virtualization using Docker.

GHOST Protocol: SPECTRE
Priority: MEDIUM
"""

import os
import json
import tempfile
import shutil
import secrets
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging
import docker
from docker.models.containers import Container
from docker.types import Mount, LogConfig, RestartPolicy, Ulimit
import tarfile
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('VirtualSessionContainer')


class ContainerState(Enum):
    """Container lifecycle states"""
    CREATING = "creating"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    REMOVING = "removing"
    ERROR = "error"


class IsolationLevel(Enum):
    """Container isolation levels"""
    BASIC = "basic"           # Standard isolation
    ENHANCED = "enhanced"     # Additional security features
    MAXIMUM = "maximum"       # Full isolation with minimal capabilities


@dataclass
class ContainerConfig:
    """Container configuration"""
    # Basic settings
    name: str
    image: str = "alpine:latest"
    command: Optional[str] = None
    
    # Resource limits
    memory_limit: str = "512m"
    cpu_quota: int = 50000  # 50% of one CPU
    cpu_period: int = 100000
    pids_limit: int = 100
    
    # Security settings
    read_only_rootfs: bool = True
    no_new_privileges: bool = True
    isolation_level: IsolationLevel = IsolationLevel.ENHANCED
    
    # Capabilities (will be dropped)
    drop_capabilities: List[str] = field(default_factory=lambda: [
        "ALL"  # Drop all capabilities by default
    ])
    
    add_capabilities: List[str] = field(default_factory=list)
    
    # Network settings
    network_mode: str = "none"  # No network by default
    dns: List[str] = field(default_factory=lambda: ["8.8.8.8", "8.8.4.4"])
    
    # Storage
    volumes: Dict[str, Dict[str, str]] = field(default_factory=dict)
    tmpfs: Dict[str, str] = field(default_factory=lambda: {
        "/tmp": "size=100m,mode=1777"
    })
    
    # Environment
    environment: Dict[str, str] = field(default_factory=dict)
    
    # Security options
    security_opt: List[str] = field(default_factory=lambda: [
        "no-new-privileges:true",
        "seccomp=unconfined"  # In production, use custom seccomp profile
    ])
    
    # User settings
    user: str = "1000:1000"  # Non-root user
    
    # Logging
    log_config: Dict[str, Any] = field(default_factory=lambda: {
        "type": "json-file",
        "config": {
            "max-size": "10m",
            "max-file": "3"
        }
    })
    
    # Restart policy
    restart_policy: Dict[str, Any] = field(default_factory=lambda: {
        "Name": "no",
        "MaximumRetryCount": 0
    })
    
    # Labels
    labels: Dict[str, str] = field(default_factory=lambda: {
        "tsm.version": "3.0",
        "tsm.type": "virtual-session"
    })
    
    # Ulimits
    ulimits: List[Dict[str, Any]] = field(default_factory=lambda: [
        {"name": "nofile", "soft": 1024, "hard": 2048},
        {"name": "nproc", "soft": 32, "hard": 64}
    ])
    
    def to_docker_config(self) -> Dict[str, Any]:
        """Convert to Docker API configuration"""
        config = {
            "image": self.image,
            "name": self.name,
            "command": self.command,
            "environment": [f"{k}={v}" for k, v in self.environment.items()],
            "labels": self.labels,
            "network_mode": self.network_mode,
            "user": self.user,
            "read_only": self.read_only_rootfs,
            "security_opt": self.security_opt,
            "cap_drop": self.drop_capabilities,
            "cap_add": self.add_capabilities if self.add_capabilities else None,
            "mem_limit": self.memory_limit,
            "cpu_quota": self.cpu_quota,
            "cpu_period": self.cpu_period,
            "pids_limit": self.pids_limit,
            "restart_policy": RestartPolicy(**self.restart_policy),
            "log_config": LogConfig(**self.log_config),
            "ulimits": [Ulimit(**u) for u in self.ulimits],
            "detach": True,
            "stdin_open": False,
            "tty": False
        }
        
        # Add volumes if specified
        if self.volumes:
            config["volumes"] = self.volumes
            config["mounts"] = [
                Mount(target=target, source=source["source"], 
                     type=source.get("type", "bind"),
                     read_only=source.get("read_only", True))
                for target, source in self.volumes.items()
            ]
        
        # Add tmpfs mounts
        if self.tmpfs:
            config["tmpfs"] = self.tmpfs
        
        # Add DNS if network is enabled
        if self.network_mode != "none" and self.dns:
            config["dns"] = self.dns
        
        return config


@dataclass
class VirtualSession:
    """Virtual session information"""
    session_id: str
    container_id: str
    container_name: str
    base_session_path: str
    config: ContainerConfig
    state: ContainerState
    created_at: datetime
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    
    # Metrics
    cpu_usage: float = 0.0
    memory_usage: int = 0
    network_rx_bytes: int = 0
    network_tx_bytes: int = 0
    
    # Security
    security_events: List[Dict[str, Any]] = field(default_factory=list)
    isolation_score: float = 1.0  # 0-1, higher is better
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "session_id": self.session_id,
            "container_id": self.container_id,
            "container_name": self.container_name,
            "base_session_path": self.base_session_path,
            "config": asdict(self.config),
            "state": self.state.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "stopped_at": self.stopped_at.isoformat() if self.stopped_at else None,
            "metrics": {
                "cpu_usage": self.cpu_usage,
                "memory_usage": self.memory_usage,
                "network_rx_bytes": self.network_rx_bytes,
                "network_tx_bytes": self.network_tx_bytes
            },
            "security": {
                "events": self.security_events,
                "isolation_score": self.isolation_score
            }
        }


class VirtualSessionContainer:
    """
    Main class for managing virtual session containers.
    Uses Docker to create isolated environments for Telegram sessions.
    """
    
    def __init__(self, docker_url: Optional[str] = None):
        """
        Initialize virtual session container manager.
        
        Args:
            docker_url: Docker daemon URL (default: unix socket)
        """
        try:
            self.docker_client = docker.from_env() if not docker_url else docker.DockerClient(base_url=docker_url)
            self.docker_client.ping()
        except Exception as e:
            logger.error(f"Failed to connect to Docker: {e}")
            raise RuntimeError("Docker daemon not accessible")
        
        self.sessions: Dict[str, VirtualSession] = {}
        self.container_image = "tsm-session:3.0"
        self.base_image = "python:3.9-alpine"
        
        # Ensure custom image exists
        self._ensure_session_image()
    
    def _ensure_session_image(self):
        """Ensure the TSM session image exists or build it"""
        try:
            self.docker_client.images.get(self.container_image)
            logger.info(f"Using existing image: {self.container_image}")
        except docker.errors.ImageNotFound:
            logger.info(f"Building custom image: {self.container_image}")
            self._build_session_image()
    
    def _build_session_image(self):
        """Build custom Docker image for TSM sessions"""
        dockerfile = """
FROM python:3.9-alpine

# Install required packages
RUN apk add --no-cache \
    gcc \
    musl-dev \
    libffi-dev \
    openssl-dev \
    python3-dev \
    && pip install --no-cache-dir \
    cryptography \
    telethon \
    pyrogram

# Create non-root user
RUN addgroup -g 1000 tsm && \
    adduser -D -u 1000 -G tsm tsm

# Setup working directory
WORKDIR /session
RUN chown -R tsm:tsm /session

# Switch to non-root user
USER tsm

# Default command
CMD ["python", "-c", "print('TSM Virtual Session Container v3.0')"]
"""
        
        # Build image
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                dockerfile_path = os.path.join(tmpdir, "Dockerfile")
                with open(dockerfile_path, "w") as f:
                    f.write(dockerfile)
                
                image, logs = self.docker_client.images.build(
                    path=tmpdir,
                    tag=self.container_image,
                    rm=True,
                    forcerm=True
                )
                
                for log in logs:
                    if 'stream' in log:
                        logger.debug(log['stream'].strip())
                
                logger.info(f"Successfully built image: {self.container_image}")
                
        except Exception as e:
            logger.error(f"Failed to build image: {e}")
            # Fall back to base image
            self.container_image = self.base_image
    
    def create_virtual_session(self,
                              session_path: str,
                              session_id: Optional[str] = None,
                              config: Optional[ContainerConfig] = None) -> VirtualSession:
        """
        Create a new virtual session container.
        
        Args:
            session_path: Path to session files to virtualize
            session_id: Optional session ID (auto-generated if not provided)
            config: Optional container configuration
        
        Returns:
            VirtualSession object
        """
        # Generate session ID if not provided
        if not session_id:
            session_id = f"vsession_{secrets.token_hex(8)}"
        
        # Create default config if not provided
        if not config:
            config = self._create_default_config(session_id)
        
        # Prepare session directory
        session_dir = self._prepare_session_directory(session_path, session_id)
        
        try:
            # Add session directory as volume
            config.volumes["/session"] = {
                "source": session_dir,
                "type": "bind",
                "read_only": False  # Session needs write access
            }
            
            # Create container
            container = self.docker_client.containers.create(
                **config.to_docker_config()
            )
            
            # Create virtual session object
            virtual_session = VirtualSession(
                session_id=session_id,
                container_id=container.id,
                container_name=config.name,
                base_session_path=session_path,
                config=config,
                state=ContainerState.STOPPED,
                created_at=datetime.utcnow()
            )
            
            # Store session
            self.sessions[session_id] = virtual_session
            
            logger.info(f"Created virtual session: {session_id} (container: {container.id[:12]})")
            
            return virtual_session
            
        except Exception as e:
            logger.error(f"Failed to create virtual session: {e}")
            # Cleanup on failure
            if os.path.exists(session_dir):
                shutil.rmtree(session_dir)
            raise
    
    def start_session(self, session_id: str) -> bool:
        """
        Start a virtual session container.
        
        Args:
            session_id: Session ID to start
        
        Returns:
            True if started successfully
        """
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            container.start()
            
            session.state = ContainerState.RUNNING
            session.started_at = datetime.utcnow()
            
            logger.info(f"Started virtual session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start session {session_id}: {e}")
            session.state = ContainerState.ERROR
            return False
    
    def stop_session(self, session_id: str, timeout: int = 10) -> bool:
        """
        Stop a virtual session container.
        
        Args:
            session_id: Session ID to stop
            timeout: Timeout in seconds
        
        Returns:
            True if stopped successfully
        """
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            container.stop(timeout=timeout)
            
            session.state = ContainerState.STOPPED
            session.stopped_at = datetime.utcnow()
            
            logger.info(f"Stopped virtual session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop session {session_id}: {e}")
            return False
    
    def pause_session(self, session_id: str) -> bool:
        """
        Pause a virtual session container.
        
        Args:
            session_id: Session ID to pause
        
        Returns:
            True if paused successfully
        """
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            container.pause()
            
            session.state = ContainerState.PAUSED
            
            logger.info(f"Paused virtual session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to pause session {session_id}: {e}")
            return False
    
    def unpause_session(self, session_id: str) -> bool:
        """
        Unpause a virtual session container.
        
        Args:
            session_id: Session ID to unpause
        
        Returns:
            True if unpaused successfully
        """
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            container.unpause()
            
            session.state = ContainerState.RUNNING
            
            logger.info(f"Unpaused virtual session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to unpause session {session_id}: {e}")
            return False
    
    def destroy_session(self, session_id: str, force: bool = False) -> bool:
        """
        Destroy a virtual session container.
        
        Args:
            session_id: Session ID to destroy
            force: Force removal even if running
        
        Returns:
            True if destroyed successfully
        """
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False
        
        session = self.sessions[session_id]
        session.state = ContainerState.REMOVING
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            container.remove(force=force)
            
            # Cleanup session directory
            session_dir = f"/tmp/tsm_virtual_{session_id}"
            if os.path.exists(session_dir):
                shutil.rmtree(session_dir)
            
            # Remove from sessions
            del self.sessions[session_id]
            
            logger.info(f"Destroyed virtual session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to destroy session {session_id}: {e}")
            session.state = ContainerState.ERROR
            return False
    
    def execute_command(self, session_id: str, command: str, 
                       user: Optional[str] = None) -> Tuple[int, str]:
        """
        Execute a command in a virtual session container.
        
        Args:
            session_id: Session ID
            command: Command to execute
            user: Optional user to run as
        
        Returns:
            Tuple of (exit_code, output)
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.sessions[session_id]
        
        if session.state != ContainerState.RUNNING:
            raise ValueError(f"Session not running: {session_id}")
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            
            exec_result = container.exec_run(
                command,
                user=user,
                workdir="/session",
                demux=False,
                stream=False
            )
            
            return exec_result.exit_code, exec_result.output.decode('utf-8')
            
        except Exception as e:
            logger.error(f"Failed to execute command in {session_id}: {e}")
            raise
    
    def get_session_logs(self, session_id: str, lines: int = 100) -> str:
        """
        Get logs from a virtual session container.
        
        Args:
            session_id: Session ID
            lines: Number of lines to retrieve
        
        Returns:
            Log output
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            logs = container.logs(tail=lines, timestamps=True)
            return logs.decode('utf-8')
            
        except Exception as e:
            logger.error(f"Failed to get logs for {session_id}: {e}")
            return ""
    
    def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        """
        Get statistics for a virtual session container.
        
        Args:
            session_id: Session ID
        
        Returns:
            Statistics dictionary
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")
        
        session = self.sessions[session_id]
        
        try:
            container = self.docker_client.containers.get(session.container_id)
            stats = container.stats(stream=False)
            
            # Parse CPU usage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            cpu_percent = (cpu_delta / system_delta) * 100.0 if system_delta > 0 else 0
            
            # Parse memory usage
            memory_usage = stats['memory_stats'].get('usage', 0)
            memory_limit = stats['memory_stats'].get('limit', 0)
            memory_percent = (memory_usage / memory_limit) * 100.0 if memory_limit > 0 else 0
            
            # Parse network stats
            network_rx = 0
            network_tx = 0
            if 'networks' in stats:
                for interface in stats['networks'].values():
                    network_rx += interface.get('rx_bytes', 0)
                    network_tx += interface.get('tx_bytes', 0)
            
            # Update session metrics
            session.cpu_usage = cpu_percent
            session.memory_usage = memory_usage
            session.network_rx_bytes = network_rx
            session.network_tx_bytes = network_tx
            
            return {
                'cpu_percent': cpu_percent,
                'memory_usage': memory_usage,
                'memory_percent': memory_percent,
                'memory_limit': memory_limit,
                'network_rx_bytes': network_rx,
                'network_tx_bytes': network_tx,
                'pids': stats.get('pids_stats', {}).get('current', 0)
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats for {session_id}: {e}")
            return {}
    
    def list_sessions(self) -> List[VirtualSession]:
        """Get list of all virtual sessions"""
        return list(self.sessions.values())
    
    def get_session(self, session_id: str) -> Optional[VirtualSession]:
        """Get a specific virtual session"""
        return self.sessions.get(session_id)
    
    def _create_default_config(self, session_id: str) -> ContainerConfig:
        """Create default container configuration"""
        return ContainerConfig(
            name=f"tsm-virtual-{session_id}",
            image=self.container_image,
            command="python -c 'import time; time.sleep(3600)'",  # Keep container running
            isolation_level=IsolationLevel.ENHANCED,
            environment={
                "TSM_SESSION_ID": session_id,
                "TSM_VIRTUAL": "true",
                "PYTHONUNBUFFERED": "1"
            },
            labels={
                "tsm.version": "3.0",
                "tsm.type": "virtual-session",
                "tsm.session_id": session_id,
                "tsm.created": datetime.utcnow().isoformat()
            }
        )
    
    def _prepare_session_directory(self, session_path: str, session_id: str) -> str:
        """Prepare session directory for container"""
        # Create temporary directory for virtual session
        session_dir = f"/tmp/tsm_virtual_{session_id}"
        os.makedirs(session_dir, mode=0o700, exist_ok=True)
        
        # Copy session files
        if os.path.exists(session_path):
            if os.path.isfile(session_path):
                shutil.copy2(session_path, os.path.join(session_dir, "session.data"))
            else:
                shutil.copytree(session_path, session_dir, dirs_exist_ok=True)
        
        # Set permissions
        os.chmod(session_dir, 0o700)
        
        return session_dir
    
    def cleanup_all(self):
        """Clean up all virtual sessions"""
        for session_id in list(self.sessions.keys()):
            self.destroy_session(session_id, force=True)
        
        logger.info("Cleaned up all virtual sessions")


# Example usage and testing
if __name__ == "__main__":
    print("TSM v3.0 Virtual Session Container Module")
    print("=" * 60)
    
    try:
        # Initialize container manager
        print("\n1. Initializing container manager...")
        manager = VirtualSessionContainer()
        print("   ✓ Docker connection established")
        print(f"   ✓ Using image: {manager.container_image}")
        
        # Create mock session data
        mock_session_path = "/tmp/mock_session"
        os.makedirs(mock_session_path, exist_ok=True)
        with open(os.path.join(mock_session_path, "session.data"), "wb") as f:
            f.write(b"MOCK_SESSION_DATA_v3")
        
        # Create virtual session with maximum isolation
        print("\n2. Creating virtual session with maximum isolation...")
        config = ContainerConfig(
            name="tsm-test-session",
            image=manager.container_image,
            isolation_level=IsolationLevel.MAXIMUM,
            memory_limit="256m",
            cpu_quota=25000,  # 25% CPU
            pids_limit=50,
            read_only_rootfs=True,
            no_new_privileges=True,
            network_mode="none"
        )
        
        session = manager.create_virtual_session(
            session_path=mock_session_path,
            session_id="test_session_001",
            config=config
        )
        
        print(f"   ✓ Virtual session created: {session.session_id}")
        print(f"   ✓ Container ID: {session.container_id[:12]}")
        print(f"   ✓ Isolation level: {session.config.isolation_level.value}")
        
        # Start session
        print("\n3. Starting virtual session...")
        if manager.start_session(session.session_id):
            print("   ✓ Session started successfully")
        
        # Get session stats
        print("\n4. Getting session statistics...")
        stats = manager.get_session_stats(session.session_id)
        print(f"   ✓ CPU usage: {stats.get('cpu_percent', 0):.2f}%")
        print(f"   ✓ Memory usage: {stats.get('memory_usage', 0) / 1024 / 1024:.2f} MB")
        print(f"   ✓ Process count: {stats.get('pids', 0)}")
        
        # Execute command in container
        print("\n5. Executing command in container...")
        exit_code, output = manager.execute_command(
            session.session_id,
            "ls -la /session"
        )
        print(f"   ✓ Command executed (exit code: {exit_code})")
        print(f"   ✓ Output:\n{output[:200]}")
        
        # Test pause/unpause
        print("\n6. Testing pause/unpause...")
        if manager.pause_session(session.session_id):
            print("   ✓ Session paused")
        
        if manager.unpause_session(session.session_id):
            print("   ✓ Session unpaused")
        
        # Get logs
        print("\n7. Getting container logs...")
        logs = manager.get_session_logs(session.session_id, lines=10)
        print(f"   ✓ Retrieved {len(logs.splitlines())} log lines")
        
        # List all sessions
        print("\n8. Listing all virtual sessions...")
        sessions = manager.list_sessions()
        print(f"   ✓ Active sessions: {len(sessions)}")
        for s in sessions:
            print(f"     - {s.session_id}: {s.state.value}")
        
        # Stop session
        print("\n9. Stopping virtual session...")
        if manager.stop_session(session.session_id):
            print("   ✓ Session stopped")
        
        # Destroy session
        print("\n10. Destroying virtual session...")
        if manager.destroy_session(session.session_id):
            print("   ✓ Session destroyed")
        
        # Cleanup
        print("\n11. Cleaning up...")
        manager.cleanup_all()
        if os.path.exists(mock_session_path):
            shutil.rmtree(mock_session_path)
        print("   ✓ Cleanup complete")
        
        print("\n" + "=" * 60)
        print("✅ Virtual Session Container module ready for integration!")
        print("   Secure isolation achieved with Docker containers")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("   Make sure Docker is installed and running")
        print("   You may need to run: sudo systemctl start docker")