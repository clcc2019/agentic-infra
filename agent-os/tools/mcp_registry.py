"""
MCP 可插拔注册中心 — 基于 YAML 配置自动发现和管理 MCP Servers。

核心设计：
1. 声明式配置：通过 mcp_servers.yaml 声明所有 MCP 服务端点
2. 自动发现：启动时连接 MCP Server，获取工具列表
3. 按 query 智能选择：根据用户查询关键词，选择相关工具子集注入 Agent
4. 热加载/热移除：运行时增删 MCP Server，无需重启
5. 健康检查：定期探活，自动标记不可用的 Server

配置文件格式 (mcp_servers.yaml):
```yaml
servers:
  - name: aianalysis
    url: http://localhost:8081/mcp
    description: 可观测分析（指标/日志/告警/追踪）
    enabled: true
    tags: [monitoring, logging, alerting, tracing]
    trigger_keywords: [指标, 告警, 日志, Pod, 节点, 集群, Ceph, 数据库]

  - name: argocd
    url: http://localhost:8082/mcp
    description: ArgoCD GitOps 部署管理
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
    """单个 MCP Server 的声明式配置。"""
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
    """MCP Server 的运行时状态。"""
    config: MCPServerConfig
    mcp_tools: MCPTools | None = None
    connected: bool = False
    tool_count: int = 0
    last_check: float = 0
    error: str = ""


class MCPRegistry:
    """
    MCP 可插拔注册中心。

    支持：
    - 从 YAML 配置文件加载 MCP 定义
    - 从代码动态注册/注销
    - 启动时自动连接并发现工具
    - 按 query 智能路由工具
    - 运行时热加载新的 MCP Server
    """

    def __init__(self):
        self._servers: dict[str, MCPServerState] = {}
        self._lock = asyncio.Lock()

    # ── 配置加载 ──────────────────────────────────────────────

    def load_from_yaml(self, config_path: str | Path) -> int:
        """从 YAML 配置文件加载 MCP Server 定义。返回加载数量。"""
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
        """从环境变量/代码传入的 dict 列表加载。"""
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

    # ── 动态注册/注销 ──────────────────────────────────────────

    def register(self, config: MCPServerConfig) -> None:
        """动态注册一个 MCP Server（运行时热加载）。"""
        self._servers[config.name] = MCPServerState(config=config)
        logger.info("Registered MCP server: %s → %s", config.name, config.url)

    async def unregister(self, name: str) -> None:
        """动态注销并断开一个 MCP Server。"""
        state = self._servers.pop(name, None)
        if state and state.mcp_tools:
            try:
                await state.mcp_tools.close()
            except Exception:
                pass
        logger.info("Unregistered MCP server: %s", name)

    # ── 连接管理 ──────────────────────────────────────────────

    async def connect_all(self) -> dict[str, bool]:
        """并发连接所有已注册的 MCP Server。返回连接结果。"""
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
        """断开所有 MCP Server 连接。"""
        for state in self._servers.values():
            if state.mcp_tools:
                try:
                    await state.mcp_tools.close()
                except Exception:
                    pass
                state.connected = False

    async def reconnect(self, name: str) -> bool:
        """重连指定 MCP Server。"""
        state = self._servers.get(name)
        if not state:
            return False
        if state.mcp_tools:
            try:
                await state.mcp_tools.close()
            except Exception:
                pass
        return await self._connect_one(name)

    # ── 工具查询 ──────────────────────────────────────────────

    def get_all_mcp_tools(self) -> list[MCPTools]:
        """获取所有已连接的 MCPTools 实例。"""
        return [s.mcp_tools for s in self._servers.values() if s.connected and s.mcp_tools]

    def get_mcp_tools(self, name: str) -> MCPTools | None:
        """按名称获取 MCPTools 实例。"""
        state = self._servers.get(name)
        if state and state.connected and state.mcp_tools:
            return state.mcp_tools
        return None

    def get_mcp_tools_by_tags(self, tags: list[str]) -> list[MCPTools]:
        """按 tag 获取 MCPTools 实例。"""
        result = []
        for state in self._servers.values():
            if not state.connected or not state.mcp_tools:
                continue
            if any(tag in state.config.tags for tag in tags):
                result.append(state.mcp_tools)
        return result

    def get_tools_for_query(self, query: str) -> list[MCPTools]:
        """
        根据用户查询智能选择相关的 MCP 工具集。

        匹配逻辑：
        1. 始终包含通用工具（tag 含 monitoring 或 alerting）
        2. 按 trigger_keywords 匹配专业工具
        3. 按 tags 匹配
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

    # ── 状态查询 ──────────────────────────────────────────────

    def get_server_status(self) -> list[dict[str, Any]]:
        """获取所有 MCP Server 的状态摘要。"""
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
        """生成人类可读的 MCP 状态摘要（用于 prompt 注入）。"""
        total = len(self._servers)
        connected = self.get_connected_count()
        lines = [f"## MCP 工具服务 ({connected}/{total} 在线)\n"]
        for state in self._servers.values():
            cfg = state.config
            status = "✅" if state.connected else "❌"
            lines.append(f"- {status} **{cfg.name}**: {cfg.description}")
            if cfg.tags:
                lines.append(f"  标签: {', '.join(cfg.tags)}")
        return "\n".join(lines)

    # ── 健康检查 ──────────────────────────────────────────────

    async def health_check(self) -> dict[str, bool]:
        """对所有 MCP Server 执行健康检查，自动重连断开的。"""
        results = {}
        for name, state in self._servers.items():
            if not state.connected:
                ok = await self._connect_one(name)
                results[name] = ok
            else:
                results[name] = True
                state.last_check = time.time()
        return results


# ── 全局单例 ────────────────────────────────────────────────────

_mcp_registry: MCPRegistry | None = None


def get_mcp_registry() -> MCPRegistry:
    global _mcp_registry
    if _mcp_registry is None:
        _mcp_registry = MCPRegistry()
    return _mcp_registry


def reset_mcp_registry() -> None:
    global _mcp_registry
    _mcp_registry = None
