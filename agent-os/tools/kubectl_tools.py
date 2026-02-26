"""kubectl operations toolkit - K8s resource operations with approval flow.

Executes actual kubectl commands via deploy-mcp-server.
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
    """Create kubectl toolkit."""

    async def kubectl_get(
        resource_type: str,
        name: str = "",
        namespace: str = "default",
        label_selector: str = "",
        output_format: str = "wide",
    ) -> str:
        """Get K8s resource info.

        Args:
            resource_type: Resource type (pods, deployments, services, nodes, etc.)
            name: Resource name; empty lists all
            namespace: Namespace
            label_selector: Label selector
            output_format: Output format (wide, yaml, json)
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
        """Describe detailed info of a K8s resource.

        Args:
            resource_type: Resource type
            name: Resource name
            namespace: Namespace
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
        """Apply K8s YAML manifest.

        Args:
            manifest_yaml: Manifest content in YAML format
            namespace: Target namespace
            dry_run: Preview only (dry-run=client)
        """
        result = await _call_deploy_mcp(
            "kubectl_apply",
            {"manifest_yaml": manifest_yaml, "namespace": namespace, "dry_run": dry_run},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def create_namespace(name: str, labels: Optional[dict] = None) -> str:
        """Create K8s namespace.

        Args:
            name: Namespace name
            labels: Labels dict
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
        """Scale K8s resource.

        Args:
            resource_type: Resource type (deployment, statefulset)
            name: Resource name
            namespace: Namespace
            replicas: Target replica count
        """
        result = await _call_deploy_mcp(
            "kubectl_scale",
            {"resource_type": resource_type, "name": name, "namespace": namespace, "replicas": replicas},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    return [kubectl_get, kubectl_describe, kubectl_apply, create_namespace, kubectl_scale]
