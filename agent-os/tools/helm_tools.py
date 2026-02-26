"""Helm 操作工具集 - 带审批机制的 Helm 部署操作。

通过 deploy-mcp-server 执行实际的 Helm 命令，
这里提供 Agent 直接调用的 Tool 封装，对变更类操作添加审批。
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import httpx

from agent_os.config import settings

logger = logging.getLogger(__name__)

DEPLOY_MCP_BASE = settings.deploy_mcp_url.replace("/mcp", "")


async def _call_deploy_mcp(tool_name: str, arguments: dict) -> dict:
    """通过 MCP 协议调用 deploy-mcp-server 的工具。"""
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{DEPLOY_MCP_BASE}/mcp",
            json={"method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        )
        resp.raise_for_status()
        return resp.json()


def create_helm_toolkit():
    """创建 Helm 工具集，供 Agent 使用。

    返回一个工具函数列表，可直接传入 Agent(tools=[...])。
    """

    async def helm_deploy(
        release_name: str,
        chart: str,
        namespace: str,
        repo_url: str = "",
        version: str = "",
        values: Optional[dict] = None,
        create_namespace: bool = True,
        dry_run: bool = False,
    ) -> str:
        """部署或升级 Helm Release。

        先执行 dry-run 预览变更内容，返回差异供审批确认。
        如果 dry_run=True，仅返回渲染结果不执行实际部署。

        Args:
            release_name: Release 名称
            chart: Chart 名称（如 victoria-metrics-k8s-stack）
            namespace: 目标命名空间
            repo_url: Helm 仓库 URL
            version: Chart 版本
            values: 自定义 values 字典
            create_namespace: 是否自动创建命名空间
            dry_run: 是否仅预览
        """
        args = {
            "release_name": release_name,
            "chart": chart,
            "namespace": namespace,
            "create_namespace": create_namespace,
            "dry_run": dry_run,
            "wait": True,
            "timeout": "600s",
        }
        if repo_url:
            args["repo_url"] = repo_url
        if version:
            args["version"] = version
        if values:
            args["values"] = json.dumps(values)

        result = await _call_deploy_mcp("helm_upgrade", {**args, "install": True})
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def helm_rollback(
        release_name: str,
        namespace: str,
        revision: int = 0,
    ) -> str:
        """回滚 Helm Release 到指定版本。

        Args:
            release_name: Release 名称
            namespace: 命名空间
            revision: 目标版本号，0 表示上一个版本
        """
        result = await _call_deploy_mcp(
            "helm_rollback",
            {"release_name": release_name, "namespace": namespace, "revision": revision, "wait": True},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def helm_status(release_name: str, namespace: str) -> str:
        """查询 Helm Release 的当前状态。

        Args:
            release_name: Release 名称
            namespace: 命名空间
        """
        result = await _call_deploy_mcp(
            "helm_status",
            {"release_name": release_name, "namespace": namespace},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def helm_list(namespace: str = "", all_namespaces: bool = False) -> str:
        """列出 Helm Release 列表。

        Args:
            namespace: 指定命名空间，为空则查看默认
            all_namespaces: 是否查看所有命名空间
        """
        result = await _call_deploy_mcp(
            "helm_list",
            {"namespace": namespace, "all_namespaces": all_namespaces},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    return [helm_deploy, helm_rollback, helm_status, helm_list]
