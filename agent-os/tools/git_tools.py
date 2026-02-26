"""Git operations toolkit - GitOps repository management.

Executes Git operations and Manifest generation via gitops-mcp-server.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import httpx

from agent_os.config import settings

logger = logging.getLogger(__name__)

GITOPS_MCP_BASE = settings.gitops_mcp_url.replace("/mcp", "")


async def _call_gitops_mcp(tool_name: str, arguments: dict) -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{GITOPS_MCP_BASE}/mcp",
            json={"method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        )
        resp.raise_for_status()
        return resp.json()


def create_git_toolkit():
    """Create Git/GitOps toolkit."""

    async def git_clone_repo(repo_url: str, branch: str = "main") -> str:
        """Clone a Git repository to local workspace.

        Args:
            repo_url: Git repository URL
            branch: Branch name
        """
        result = await _call_gitops_mcp(
            "git_clone",
            {"repo_url": repo_url, "branch": branch, "token": settings.git_token},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def update_helm_values(repo_dir: str, chart_path: str, updates: dict) -> str:
        """Update config values in Helm values.yaml.

        Supports nested paths, e.g. "server.resources.requests.memory": "4Gi"

        Args:
            repo_dir: Local repository path
            chart_path: Relative path to values.yaml
            updates: Key-value dict to update
        """
        result = await _call_gitops_mcp(
            "update_helm_values",
            {"repo_dir": repo_dir, "chart_path": chart_path, "updates": updates},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def create_argocd_app_manifest(
        name: str,
        project: str,
        repo_url: str,
        path: str,
        revision: str = "HEAD",
        destination_server: str = "https://kubernetes.default.svc",
        destination_namespace: str = "default",
        auto_sync: bool = True,
        helm_values: Optional[dict] = None,
    ) -> str:
        """Generate ArgoCD Application YAML manifest.

        Args:
            name: Application name
            project: ArgoCD Project
            repo_url: Git repository URL
            path: Chart path in repository
            revision: Git revision (branch/tag/commit)
            destination_server: Target cluster API Server
            destination_namespace: Target namespace
            auto_sync: Enable auto sync
            helm_values: Helm values override
        """
        sync_policy = "automated" if auto_sync else "manual"
        result = await _call_gitops_mcp(
            "create_argocd_application",
            {
                "name": name,
                "project": project,
                "repo_url": repo_url,
                "path": path,
                "revision": revision,
                "destination_server": destination_server,
                "destination_namespace": destination_namespace,
                "sync_policy": sync_policy,
                "helm_values": helm_values or {},
            },
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def git_commit_and_push(
        repo_dir: str,
        message: str,
        files: Optional[list[str]] = None,
        branch: str = "",
    ) -> str:
        """Commit and push changes to remote repository.

        Args:
            repo_dir: Local repository path
            message: Commit message
            files: File list to commit; empty means all changes
            branch: Branch to push
        """
        commit_result = await _call_gitops_mcp(
            "git_commit",
            {"repo_dir": repo_dir, "message": message, "files": files or []},
        )
        push_result = await _call_gitops_mcp(
            "git_push",
            {"repo_dir": repo_dir, "branch": branch or settings.git_branch},
        )
        return json.dumps(
            {"commit": commit_result, "push": push_result},
            ensure_ascii=False,
            indent=2,
        )

    return [git_clone_repo, update_helm_values, create_argocd_app_manifest, git_commit_and_push]
