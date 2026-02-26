"""SSH connection manager — connection pooling, supports key and password authentication."""

import asyncio
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

import asyncssh

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT = int(os.getenv("SSH_CONNECT_TIMEOUT", "10"))
EXEC_TIMEOUT = int(os.getenv("SSH_EXEC_TIMEOUT", "30"))


@dataclass
class HostConfig:
    name: str
    host: str
    port: int = 22
    user: str = "root"
    key_path: str = ""
    password: str = ""


class SSHManager:
    """Manages SSH connection pool for multiple hosts."""

    def __init__(self):
        self._hosts: dict[str, HostConfig] = {}
        self._connections: dict[str, asyncssh.SSHClientConnection] = {}
        self._lock = asyncio.Lock()
        self._load_hosts_from_env()

    def _load_hosts_from_env(self):
        """Load host list from environment variable. Format: LINUX_HOSTS=name1:host1:port:user:key,name2:..."""
        hosts_str = os.getenv("LINUX_HOSTS", "")
        if not hosts_str:
            return
        for entry in hosts_str.split(","):
            parts = entry.strip().split(":")
            if len(parts) >= 2:
                cfg = HostConfig(
                    name=parts[0],
                    host=parts[1],
                    port=int(parts[2]) if len(parts) > 2 and parts[2] else 22,
                    user=parts[3] if len(parts) > 3 and parts[3] else "root",
                    key_path=parts[4] if len(parts) > 4 and parts[4] else "",
                )
                self._hosts[cfg.name] = cfg

    def add_host(self, config: HostConfig):
        self._hosts[config.name] = config

    def list_hosts(self) -> list[dict]:
        return [{"name": c.name, "host": c.host, "port": c.port, "user": c.user} for c in self._hosts.values()]

    def _resolve_host(self, host: str) -> HostConfig:
        """Resolve host config by name or IP."""
        if host in self._hosts:
            return self._hosts[host]
        for cfg in self._hosts.values():
            if cfg.host == host:
                return cfg
        default_user = os.getenv("SSH_DEFAULT_USER", "root")
        default_key = os.getenv("SSH_DEFAULT_KEY_PATH", "")
        return HostConfig(name=host, host=host, user=default_user, key_path=default_key)

    async def _get_connection(self, host_cfg: HostConfig) -> asyncssh.SSHClientConnection:
        key = f"{host_cfg.host}:{host_cfg.port}"
        async with self._lock:
            conn = self._connections.get(key)
            if conn and not conn.is_closed():
                return conn

            connect_kwargs: dict = {
                "host": host_cfg.host,
                "port": host_cfg.port,
                "username": host_cfg.user,
                "known_hosts": None,
                "connect_timeout": CONNECT_TIMEOUT,
            }

            key_path = host_cfg.key_path
            if not key_path:
                for default in ["~/.ssh/id_rsa", "~/.ssh/id_ed25519", "~/.ssh/id_ecdsa"]:
                    expanded = os.path.expanduser(default)
                    if os.path.exists(expanded):
                        key_path = expanded
                        break

            if key_path:
                connect_kwargs["client_keys"] = [os.path.expanduser(key_path)]
            elif host_cfg.password:
                connect_kwargs["password"] = host_cfg.password

            conn = await asyncssh.connect(**connect_kwargs)
            self._connections[key] = conn
            return conn

    async def execute(self, host: str, command: str, timeout: int | None = None) -> dict:
        """Execute command on remote host, return {stdout, stderr, exit_code}."""
        host_cfg = self._resolve_host(host)
        _timeout = timeout or EXEC_TIMEOUT
        try:
            conn = await self._get_connection(host_cfg)
            result = await asyncio.wait_for(
                conn.run(command, check=False),
                timeout=_timeout,
            )
            return {
                "stdout": result.stdout or "",
                "stderr": result.stderr or "",
                "exit_code": result.exit_status or 0,
                "host": host_cfg.host,
            }
        except asyncio.TimeoutError:
            return {"stdout": "", "stderr": f"Command timed out after {_timeout}s", "exit_code": -1, "host": host_cfg.host}
        except Exception as e:
            key = f"{host_cfg.host}:{host_cfg.port}"
            self._connections.pop(key, None)
            return {"stdout": "", "stderr": str(e), "exit_code": -1, "host": host_cfg.host}

    async def close_all(self):
        for conn in self._connections.values():
            conn.close()
        self._connections.clear()
