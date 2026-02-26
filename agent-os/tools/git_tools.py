"""Git 操作工具集 - GitOps 仓库管理。

通过 gitops-mcp-server 执行 Git 操作和 Manifest 生成。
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
    """创建 Git/GitOps 工具集。"""

    async def git_clone_repo(repo_url: str, branch: str = "main") -> str:
        """克隆 Git 仓库到本地工作目录。

        Args:
            repo_url: Git 仓库 URL
            branch: 分支名称
        """
        result = await _call_gitops_mcp(
            "git_clone",
            {"repo_url": repo_url, "branch": branch, "token": settings.git_token},
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    async def update_helm_values(repo_dir: str, chart_path: str, updates: dict) -> str:
        """更新 Helm values.yaml 中的配置值。

        支持嵌套路径，如 "server.resources.requests.memory": "4Gi"

        Args:
            repo_dir: 仓库本地路径
            chart_path: values.yaml 相对路径
            updates: 要更新的键值对字典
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
        """生成 ArgoCD Application YAML 清单。

        Args:
            name: Application 名称
            project: ArgoCD Project
            repo_url: Git 仓库 URL
            path: Chart 在仓库中的路径
            revision: Git 修订（分支/tag/commit）
            destination_server: 目标集群 API Server
            destination_namespace: 目标命名空间
            auto_sync: 是否启用自动同步
            helm_values: Helm values 覆盖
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
        """提交并推送变更到远端仓库。

        Args:
            repo_dir: 仓库本地路径
            message: 提交信息
            files: 要提交的文件列表，为空则提交所有变更
            branch: 推送的分支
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
