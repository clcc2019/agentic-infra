"""
MCP pluggable registry - auto-discover and manage MCP Servers via YAML config.

Core design:
1. Declarative config: declare all MCP service endpoints in mcp_servers.yaml
2. Auto-discovery: connect MCP Server on startup, fetch tool list
3. Query-based selection: pick relevant tool subset per user query keywords
4. Hot add/remove: add or remove MCP Server at runtime without restart
5. Health check: periodic probe, mark unavailable Servers

Config format (mcp_servers.yaml):
```yaml
servers:
  - name: aianalysis
    url: http://localhost:8081/mcp
    description: Observability analysis (metrics/logs/alerts/tracing)
    enabled: true
    tags: [monitoring, logging, alerting, tracing]
    trigger_keywords: [指标, 告警, 日志, Pod, 节点, 集群, Ceph, 数据库]

  - name: argocd
    url: http://localhost:8082/mcp
    description: ArgoCD GitOps deployment management
    enabled: true
    tags: [deploy, gitops, argocd]
    trigger_keywords: [部署, ArgoCD, 同步, 应用, GitOps, rollback]
```
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml
from agno.tools.mcp import MCPTools

logger = logging.getLogger(__name__)


@dataclass
class MCPServerConfig:
    """Declarative config for a single MCP Server."""
    name: str
    url: str
    description: str = ""
    enabled: bool = True
    tags: list[str] = field(default_factory=list)
    trigger_keywords: list[str] = field(default_factory=list)
    tool_name_prefix: str = ""
    timeout: int = 120
    max_retries: int = 2

    def __post_init__(self):
        if not self.tool_name_prefix:
            self.tool_name_prefix = self.name


@dataclass
class MCPServerState:
    """Runtime state of an MCP Server."""
    config: MCPServerConfig
    mcp_tools: MCPTools | None = None
    connected: bool = False
    tool_count: int = 0
    last_check: float = 0
    error: str = ""


class MCPRegistry:
    """
    MCP pluggable registry.

    Supports:
    - Load MCP definitions from YAML config
    - Dynamic register/unregister from code
    - Auto-connect and discover tools on startup
    - Query-based tool routing
    - Runtime hot-load new MCP Servers
    """

    def __init__(self):
        self._servers: dict[str, MCPServerState] = {}
        self._lock = asyncio.Lock()

    # ── Config loading ────────────────────────────────────────

    def load_from_yaml(self, config_path: str | Path) -> int:
        """Load MCP Server definitions from YAML config. Returns count loaded."""
        path = Path(config_path)
        if not path.exists():
            logger.warning("MCP config file not found: %s", path)
            return 0

        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        servers = data.get("servers", [])
        count = 0
        for srv_dict in servers:
            try:
                cfg = MCPServerConfig(**srv_dict)
                if cfg.enabled:
                    self._servers[cfg.name] = MCPServerState(config=cfg)
                    count += 1
                    logger.debug("Loaded MCP config: %s → %s", cfg.name, cfg.url)
            except Exception as e:
                logger.error("Invalid MCP server config: %s — %s", srv_dict, e)

        logger.info("Loaded %d MCP servers from %s", count, path)
        return count

    def load_from_env(self, env_servers: list[dict[str, Any]]) -> int:
        """Load from env vars or passed dict list."""
        count = 0
        for srv_dict in env_servers:
            try:
                cfg = MCPServerConfig(**srv_dict)
                if cfg.enabled:
                    self._servers[cfg.name] = MCPServerState(config=cfg)
                    count += 1
            except Exception as e:
                logger.error("Invalid MCP config dict: %s — %s", srv_dict, e)
        return count

    # ── Dynamic register/unregister ────────────────────────────

    def register(self, config: MCPServerConfig) -> None:
        """Register an MCP Server dynamically (runtime hot-load)."""
        self._servers[config.name] = MCPServerState(config=config)
        logger.info("Registered MCP server: %s → %s", config.name, config.url)

    async def unregister(self, name: str) -> None:
        """Unregister and disconnect an MCP Server."""
        state = self._servers.pop(name, None)
        if state and state.mcp_tools:
            try:
                await state.mcp_tools.close()
            except Exception:
                pass
        logger.info("Unregistered MCP server: %s", name)

    # ── Connection management ──────────────────────────────────

    async def connect_all(self) -> dict[str, bool]:
        """Connect all registered MCP Servers concurrently. Returns connection results."""
        results = {}
        tasks = [self._connect_one(name) for name in self._servers]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)
        for name, outcome in zip(self._servers, outcomes):
            if isinstance(outcome, Exception):
                results[name] = False
                self._servers[name].error = str(outcome)
                logger.warning("MCP connect failed: %s — %s", name, outcome)
            else:
                results[name] = outcome
        return results

    async def _connect_one(self, name: str) -> bool:
        state = self._servers.get(name)
        if not state:
            return False
        cfg = state.config
        try:
            mcp = MCPTools(url=cfg.url, tool_name_prefix=cfg.tool_name_prefix)
            await mcp.connect()
            state.mcp_tools = mcp
            state.connected = True
            state.last_check = time.time()
            state.error = ""
            logger.info("Connected MCP: %s (%s)", cfg.name, cfg.url)
            return True
        except Exception as e:
            state.connected = False
            state.error = str(e)
            logger.warning("MCP unavailable: %s (%s) — %s", cfg.name, cfg.url, e)
            return False

    async def disconnect_all(self) -> None:
        """Disconnect all MCP Server connections."""
        for state in self._servers.values():
            if state.mcp_tools:
                try:
                    await state.mcp_tools.close()
                except Exception:
                    pass
                state.connected = False

    async def reconnect(self, name: str) -> bool:
        """Reconnect the specified MCP Server."""
        state = self._servers.get(name)
        if not state:
            return False
        if state.mcp_tools:
            try:
                await state.mcp_tools.close()
            except Exception:
                pass
        return await self._connect_one(name)

    # ── Tool queries ───────────────────────────────────────────

    def get_all_mcp_tools(self) -> list[MCPTools]:
        """Get all connected MCPTools instances."""
        return [s.mcp_tools for s in self._servers.values() if s.connected and s.mcp_tools]

    def get_mcp_tools(self, name: str) -> MCPTools | None:
        """Get MCPTools instance by name."""
        state = self._servers.get(name)
        if state and state.connected and state.mcp_tools:
            return state.mcp_tools
        return None

    def get_mcp_tools_by_tags(self, tags: list[str]) -> list[MCPTools]:
        """Get MCPTools instances by tag."""
        result = []
        for state in self._servers.values():
            if not state.connected or not state.mcp_tools:
                continue
            if any(tag in state.config.tags for tag in tags):
                result.append(state.mcp_tools)
        return result

    def get_tools_for_query(self, query: str) -> list[MCPTools]:
        """
        Select relevant MCP tool set based on user query.

        Matching logic:
        1. Always include general tools (tag has monitoring or alerting)
        2. Match specialist tools by trigger_keywords
        3. Match by tags
        """
        query_lower = query.lower()
        selected: list[MCPTools] = []
        selected_names: set[str] = set()

        for state in self._servers.values():
            if not state.connected or not state.mcp_tools:
                continue

            cfg = state.config
            if cfg.name in selected_names:
                continue

            score = 0.0

            for kw in cfg.trigger_keywords:
                if kw.lower() in query_lower:
                    score += 2.0

            for tag in cfg.tags:
                if tag.lower() in query_lower:
                    score += 1.0

            if any(tag in ("monitoring", "alerting", "observability") for tag in cfg.tags):
                score += 0.1

            if score > 0:
                selected.append(state.mcp_tools)
                selected_names.add(cfg.name)

        if not selected:
            return self.get_all_mcp_tools()

        return selected

    # ── Status queries ──────────────────────────────────────────

    def get_server_status(self) -> list[dict[str, Any]]:
        """Get status summary of all MCP Servers."""
        return [
            {
                "name": state.config.name,
                "url": state.config.url,
                "description": state.config.description,
                "connected": state.connected,
                "tags": state.config.tags,
                "error": state.error,
            }
            for state in self._servers.values()
        ]

    def get_server_names(self) -> list[str]:
        return list(self._servers.keys())

    def get_connected_count(self) -> int:
        return sum(1 for s in self._servers.values() if s.connected)

    def get_summary(self) -> str:
        """Generate human-readable MCP status summary (for prompt injection)."""
        total = len(self._servers)
        connected = self.get_connected_count()
        lines = [f"## MCP Tool Services ({connected}/{total} online)\n"]
        for state in self._servers.values():
            cfg = state.config
            status = "✅" if state.connected else "❌"
            lines.append(f"- {status} **{cfg.name}**: {cfg.description}")
            if cfg.tags:
                lines.append(f"  Tags: {', '.join(cfg.tags)}")
        return "\n".join(lines)

    # ── Health check ────────────────────────────────────────────

    async def health_check(self) -> dict[str, bool]:
        """Run health check on all MCP Servers, auto-reconnect disconnected ones."""
        results = {}
        for name, state in self._servers.items():
            if not state.connected:
                ok = await self._connect_one(name)
                results[name] = ok
            else:
                results[name] = True
                state.last_check = time.time()
        return results


# ── Global singleton ────────────────────────────────────────────

_mcp_registry: MCPRegistry | None = None


def get_mcp_registry() -> MCPRegistry:
    global _mcp_registry
    if _mcp_registry is None:
        _mcp_registry = MCPRegistry()
    return _mcp_registry


def reset_mcp_registry() -> None:
    global _mcp_registry
    _mcp_registry = None
