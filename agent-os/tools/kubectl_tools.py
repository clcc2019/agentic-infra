"""kubectl 操作工具集 - 带审批机制的 K8s 资源操作。

通过 deploy-mcp-server 执行实际的 kubectl 命令。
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
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{DEPLOY_MCP_BASE}/mcp",
            json={"method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        )
        resp.raise_for_status()
        return resp.json()


def create_kubectl_toolkit():
    """创建 kubectl 工具集。"""

    async def kubectl_get(
        resource_type: str,
        name: str = "",
        namespace: str = "default",
        label_selector: str = "",
        output_format: str = "wide",
    ) -> str:
        """获取 K8s 资源信息。

        Args:
            resource_type: 资源类型（pods, deployments, services, nodes 等）
            name: 资源名称，为空则列出全部
            namespace: 命名空间
            label_selector: 标签选择器
            output_format: 输出格式（wide, yaml, json）
        """
        result = await _call_deploy_mcp(
            "kubectl_get",
            {
                "resource_type": resource_type,
                "name": name,
                "namespace": namespace,
                "label_selector": label_selector,
                "output_format": output_format,
            },
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def kubectl_describe(
        resource_type: str,
        name: str,
        namespace: str = "default",
    ) -> str:
        """描述 K8s 资源的详细信息。

        Args:
            resource_type: 资源类型
            name: 资源名称
            namespace: 命名空间
        """
        result = await _call_deploy_mcp(
            "kubectl_describe",
            {"resource_type": resource_type, "name": name, "namespace": namespace},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def kubectl_apply(
        manifest_yaml: str,
        namespace: str = "default",
        dry_run: bool = False,
    ) -> str:
        """应用 K8s YAML 清单。

        Args:
            manifest_yaml: YAML 格式的资源清单内容
            namespace: 目标命名空间
            dry_run: 是否仅预览（dry-run=client）
        """
        result = await _call_deploy_mcp(
            "kubectl_apply",
            {"manifest_yaml": manifest_yaml, "namespace": namespace, "dry_run": dry_run},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def create_namespace(name: str, labels: Optional[dict] = None) -> str:
        """创建 K8s 命名空间。

        Args:
            name: 命名空间名称
            labels: 标签字典
        """
        result = await _call_deploy_mcp(
            "create_namespace",
            {"name": name, "labels": labels or {}},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def kubectl_scale(
        resource_type: str,
        name: str,
        namespace: str,
        replicas: int,
    ) -> str:
        """扩缩容 K8s 资源。

        Args:
            resource_type: 资源类型（deployment, statefulset）
            name: 资源名称
            namespace: 命名空间
            replicas: 目标副本数
        """
        result = await _call_deploy_mcp(
            "kubectl_scale",
            {"resource_type": resource_type, "name": name, "namespace": namespace, "replicas": replicas},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    return [kubectl_get, kubectl_describe, kubectl_apply, create_namespace, kubectl_scale]
