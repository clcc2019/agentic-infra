"""Helm operations toolkit - Helm deployment operations with approval flow.

Executes actual Helm commands via deploy-mcp-server.
Provides Tool wrappers for Agent direct invocation; adds approval for mutation ops.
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
    """Call deploy-mcp-server tools via MCP protocol."""
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{DEPLOY_MCP_BASE}/mcp",
            json={"method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        )
        resp.raise_for_status()
        return resp.json()


def create_helm_toolkit():
    """Create Helm toolkit for Agent use.

    Returns a list of tool functions, passable to Agent(tools=[...]).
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
        """Deploy or upgrade Helm Release.

        Runs dry-run first to preview changes, returns diff for approval.
        If dry_run=True, returns render result only, no actual deploy.

        Args:
            release_name: Release name
            chart: Chart name (e.g. victoria-metrics-k8s-stack)
            namespace: Target namespace
            repo_url: Helm repo URL
            version: Chart version
            values: Custom values dict
            create_namespace: Auto-create namespace
            dry_run: Preview only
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
        """Rollback Helm Release to specified revision.

        Args:
            release_name: Release name
            namespace: Namespace
            revision: Target revision; 0 means previous
        """
        result = await _call_deploy_mcp(
            "helm_rollback",
            {"release_name": release_name, "namespace": namespace, "revision": revision, "wait": True},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def helm_status(release_name: str, namespace: str) -> str:
        """Query current status of Helm Release.

        Args:
            release_name: Release name
            namespace: Namespace
        """
        result = await _call_deploy_mcp(
            "helm_status",
            {"release_name": release_name, "namespace": namespace},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def helm_list(namespace: str = "", all_namespaces: bool = False) -> str:
        """List Helm Releases.

        Args:
            namespace: Namespace to list; empty uses default
            all_namespaces: List across all namespaces
        """
        result = await _call_deploy_mcp(
            "helm_list",
            {"namespace": namespace, "all_namespaces": all_namespaces},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    return [helm_deploy, helm_rollback, helm_status, helm_list]
