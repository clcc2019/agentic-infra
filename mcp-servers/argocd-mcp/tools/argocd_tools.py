"""
ArgoCD MCP 工具实现。

提供与 ArgoCD API 交互的完整工具集，包括应用管理、同步、仓库和项目管理。
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field

# 配置日志
logger = logging.getLogger(__name__)

# 环境变量
ARGOCD_SERVER = os.environ.get("ARGOCD_SERVER", "http://localhost:8080").rstrip("/")
ARGOCD_AUTH_TOKEN = os.environ.get("ARGOCD_AUTH_TOKEN", "")
ARGOCD_INSECURE = os.environ.get("ARGOCD_INSECURE", "false").lower() in ("true", "1", "yes")

# HTTP 客户端默认配置
DEFAULT_TIMEOUT = 60.0


def _get_headers() -> dict[str, str]:
    """获取 API 请求头，包含认证信息。"""
    headers = {"Content-Type": "application/json"}
    if ARGOCD_AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {ARGOCD_AUTH_TOKEN}"
    return headers


def _get_client() -> httpx.AsyncClient:
    """创建配置好的 httpx 异步客户端。"""
    return httpx.AsyncClient(
        base_url=ARGOCD_SERVER,
        headers=_get_headers(),
        timeout=DEFAULT_TIMEOUT,
        verify=not ARGOCD_INSECURE,
    )


def _handle_error(e: Exception) -> str:
    """统一的 API 错误格式化。"""
    if isinstance(e, httpx.HTTPStatusError):
        status = e.response.status_code
        try:
            body = e.response.json()
        except Exception:
            body = e.response.text
        if status == 404:
            return json.dumps({"success": False, "error": "资源未找到，请检查名称是否正确。"})
        elif status == 403:
            return json.dumps({"success": False, "error": "权限不足，无法访问该资源。"})
        elif status == 401:
            return json.dumps({"success": False, "error": "认证失败，请检查 ARGOCD_AUTH_TOKEN。"})
        elif status == 422:
            return json.dumps({"success": False, "error": f"请求验证失败: {body}"})
        return json.dumps({"success": False, "error": f"API 请求失败 (HTTP {status})", "details": str(body)})
    elif isinstance(e, httpx.TimeoutException):
        return json.dumps({"success": False, "error": "请求超时，请稍后重试。"})
    elif isinstance(e, httpx.ConnectError):
        return json.dumps({"success": False, "error": f"连接失败: {str(e)}。请检查 ARGOCD_SERVER。"})
    return json.dumps({"success": False, "error": f"未预期错误: {type(e).__name__}: {str(e)}"})


# ============== Pydantic 输入模型 ==============


class CreateApplicationInput(BaseModel):
    """创建 ArgoCD 应用的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1, max_length=253)
    project: str = Field(default="default", description="所属项目名称")
    repo_url: str = Field(..., description="Git/Helm 仓库 URL")
    target_revision: str = Field(default="HEAD", description="目标分支/标签/提交")
    path: str = Field(default=".", description="仓库中的路径")
    destination_server: str = Field(default="https://kubernetes.default.svc", description="目标集群 API Server")
    destination_namespace: str = Field(default="default", description="目标命名空间")
    sync_policy: Optional[str] = Field(
        default=None,
        description="同步策略: automated(自动同步) 或 manual(手动同步)，留空为 manual",
    )
    helm_values: Optional[str] = Field(
        default=None,
        description="Helm values 的 JSON 字符串，仅 Helm 应用需要",
    )


class SyncApplicationInput(BaseModel):
    """同步 ArgoCD 应用的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)
    prune: bool = Field(default=False, description="是否删除未在 Git 中定义的资源")
    dry_run: bool = Field(default=False, description="是否为演练模式（不实际应用）")
    force: bool = Field(default=False, description="是否强制同步")


class GetApplicationStatusInput(BaseModel):
    """获取应用状态的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)


class ListApplicationsInput(BaseModel):
    """列出应用的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    project: Optional[str] = Field(default=None, description="按项目筛选")
    namespace: Optional[str] = Field(default=None, description="按应用所在命名空间筛选")


class DeleteApplicationInput(BaseModel):
    """删除应用的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)
    cascade: bool = Field(default=False, description="是否级联删除应用管理的资源")


class RollbackApplicationInput(BaseModel):
    """回滚应用的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)
    revision_id: str = Field(..., description="要回滚到的历史版本 ID")


class GetApplicationManifestsInput(BaseModel):
    """获取应用渲染清单的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)
    revision: Optional[str] = Field(default=None, description="指定 revision，默认使用当前")


class ManageRepositoryInput(BaseModel):
    """管理仓库的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="操作: add, update, delete")
    repo_url: str = Field(..., description="仓库 URL")
    username: Optional[str] = Field(default=None, description="用户名（HTTPS）")
    password: Optional[str] = Field(default=None, description="密码（HTTPS）")
    ssh_key: Optional[str] = Field(default=None, description="SSH 私钥内容")
    type: Optional[str] = Field(default="git", description="类型: git 或 helm")


class ManageProjectInput(BaseModel):
    """管理项目的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="操作: create, update, delete")
    name: str = Field(..., description="项目名称", min_length=1)
    description: Optional[str] = Field(default=None, description="项目描述")
    source_repos: Optional[list[str]] = Field(default=None, description="允许的源仓库 URL 列表，* 表示全部")
    destinations: Optional[list[dict[str, str]]] = Field(
        default=None,
        description="允许部署的目标列表，每项含 server 和 namespace",
    )


class GetResourceTreeInput(BaseModel):
    """获取资源树的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)


class DiffApplicationInput(BaseModel):
    """对比应用状态的输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="应用名称", min_length=1)


# ============== 工具函数实现 ==============


async def create_application(params: CreateApplicationInput) -> str:
    """
    创建 ArgoCD 应用。

    根据指定的 Git/Helm 仓库、路径和目标集群创建新的 ArgoCD Application 资源。
    支持 automated 或 manual 同步策略。

    Args:
        params: 包含 name, project, repo_url, target_revision, path, destination_server,
                destination_namespace, sync_policy, helm_values 等参数。

    Returns:
        JSON 字符串，包含创建结果或错误信息。
    """
    try:
        source: dict[str, Any] = {
            "repoURL": params.repo_url,
            "targetRevision": params.target_revision,
            "path": params.path,
        }
        if params.helm_values:
            try:
                source["helm"] = {"values": json.loads(params.helm_values)}
            except json.JSONDecodeError:
                return json.dumps({"success": False, "error": "helm_values 必须是有效的 JSON 字符串"})

        application = {
            "metadata": {"name": params.name},
            "spec": {
                "project": params.project,
                "source": source,
                "destination": {
                    "server": params.destination_server,
                    "namespace": params.destination_namespace,
                },
            },
        }
        if params.sync_policy == "automated":
            application["spec"]["syncPolicy"] = {
                "automated": {"prune": True, "selfHeal": True},
            }

        async with _get_client() as client:
            resp = await client.post("/api/v1/applications", json={"application": application})
            resp.raise_for_status()
            data = resp.json()
            return json.dumps({"success": True, "application": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("create_application failed")
        return _handle_error(e)


async def sync_application(params: SyncApplicationInput) -> str:
    """
    同步 ArgoCD 应用。

    将应用的期望状态（Git 中定义）同步到目标集群。支持 prune（删除多余资源）、
    dry_run（演练）和 force（强制覆盖）选项。

    Args:
        params: 包含 name, prune, dry_run, force。

    Returns:
        JSON 字符串，包含同步结果或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        body: dict[str, Any] = {
            "prune": params.prune,
            "dryRun": params.dry_run,
        }
        if params.force:
            body["strategy"] = {"apply": {"force": True}}

        async with _get_client() as client:
            resp = await client.post(f"/api/v1/applications/{name_enc}/sync", json=body)
            resp.raise_for_status()
            data = resp.json()
            return json.dumps({"success": True, "application": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("sync_application failed")
        return _handle_error(e)


async def get_application_status(params: GetApplicationStatusInput) -> str:
    """
    获取 ArgoCD 应用的健康与同步状态。

    返回应用的 Health Status、Sync Status、最近同步时间等关键信息。

    Args:
        params: 包含 name。

    Returns:
        JSON 字符串，包含 health, sync, revision 等状态信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        async with _get_client() as client:
            resp = await client.get(f"/api/v1/applications/{name_enc}")
            resp.raise_for_status()
            app = resp.json()
            status = app.get("status", {})
            result = {
                "success": True,
                "name": app.get("metadata", {}).get("name"),
                "health": status.get("health", {}),
                "sync": status.get("sync", {}),
                "revision": status.get("sync", {}).get("revision"),
                "resources": status.get("resources", []),
            }
            return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("get_application_status failed")
        return _handle_error(e)


async def list_applications(params: ListApplicationsInput) -> str:
    """
    列出 ArgoCD 应用。

    支持按 project 和 namespace 筛选。不传参数时返回所有可见应用。

    Args:
        params: 包含 project, namespace（可选）。

    Returns:
        JSON 字符串，包含 applications 列表及各项概要信息。
    """
    try:
        query_params: dict[str, str] = {}
        if params.project:
            query_params["project"] = params.project
        if params.namespace:
            query_params["appNamespace"] = params.namespace

        async with _get_client() as client:
            resp = await client.get("/api/v1/applications", params=query_params)
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            apps = [
                {
                    "name": a.get("metadata", {}).get("name"),
                    "project": a.get("spec", {}).get("project"),
                    "health": a.get("status", {}).get("health", {}),
                    "sync": a.get("status", {}).get("sync", {}),
                }
                for a in items
            ]
            return json.dumps({"success": True, "count": len(apps), "applications": apps}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("list_applications failed")
        return _handle_error(e)


async def delete_application(params: DeleteApplicationInput) -> str:
    """
    删除 ArgoCD 应用。

    从 ArgoCD 中移除应用。cascade=True 时同时删除应用管理的集群资源。

    Args:
        params: 包含 name, cascade。

    Returns:
        JSON 字符串，包含删除结果或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        query_params = {"cascade": str(params.cascade).lower()}
        async with _get_client() as client:
            resp = await client.request(
                "DELETE", f"/api/v1/applications/{name_enc}", params=query_params
            )
            resp.raise_for_status()
            return json.dumps({"success": True, "message": f"应用 {params.name} 已删除"}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("delete_application failed")
        return _handle_error(e)


async def rollback_application(params: RollbackApplicationInput) -> str:
    """
    回滚 ArgoCD 应用到指定历史版本。

    将应用回滚到之前的某个 sync revision。revision_id 可从应用历史中获取。

    Args:
        params: 包含 name, revision_id。

    Returns:
        JSON 字符串，包含回滚结果或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        try:
            rev_id = int(params.revision_id)
        except ValueError:
            return json.dumps({"success": False, "error": "revision_id 必须是数字"})
        body = {"id": rev_id}
        async with _get_client() as client:
            resp = await client.post(f"/api/v1/applications/{name_enc}/rollback", json=body)
            resp.raise_for_status()
            data = resp.json()
            return json.dumps({"success": True, "application": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("rollback_application failed")
        return _handle_error(e)


async def get_application_manifests(params: GetApplicationManifestsInput) -> str:
    """
    获取 ArgoCD 应用渲染后的清单。

    返回经 ArgoCD 渲染的 Kubernetes 资源清单（YAML/JSON），可指定 revision。

    Args:
        params: 包含 name, revision（可选）。

    Returns:
        JSON 字符串，包含 manifests 或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        query: dict[str, str] = {}
        if params.revision:
            query["revision"] = params.revision
        async with _get_client() as client:
            resp = await client.get(f"/api/v1/applications/{name_enc}/manifests", params=query)
            resp.raise_for_status()
            data = resp.json()
            return json.dumps({"success": True, "manifests": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("get_application_manifests failed")
        return _handle_error(e)


async def manage_repository(params: ManageRepositoryInput) -> str:
    """
    管理 ArgoCD 仓库（添加/更新/删除）。

    支持 Git 和 Helm 仓库的添加、更新和删除，可配置 HTTPS 或 SSH 认证。

    Args:
        params: 包含 action(add/update/delete), repo_url, username, password, ssh_key, type。

    Returns:
        JSON 字符串，包含操作结果或错误信息。
    """
    try:
        repo_payload: dict[str, Any] = {
            "repo": params.repo_url,
            "type": params.type or "git",
        }
        if params.username:
            repo_payload["username"] = params.username
        if params.password:
            repo_payload["password"] = params.password
        if params.ssh_key:
            repo_payload["sshPrivateKey"] = params.ssh_key

        async with _get_client() as client:
            if params.action == "add":
                resp = await client.post("/api/v1/repositories", json={"repo": repo_payload})
            elif params.action == "update":
                repo_enc = quote(params.repo_url, safe="")
                resp = await client.put(f"/api/v1/repositories/{repo_enc}", json={"repo": repo_payload})
            elif params.action == "delete":
                repo_enc = quote(params.repo_url, safe="")
                resp = await client.delete(f"/api/v1/repositories/{repo_enc}")
            else:
                return json.dumps({"success": False, "error": f"未知操作: {params.action}，应为 add/update/delete"})
            resp.raise_for_status()
            data = resp.json() if resp.content else {}
            return json.dumps({"success": True, "data": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("manage_repository failed")
        return _handle_error(e)


async def manage_project(params: ManageProjectInput) -> str:
    """
    管理 ArgoCD 项目（创建/更新/删除）。

    ArgoCD Project 用于控制应用可使用的仓库和目标集群。

    Args:
        params: 包含 action(create/update/delete), name, description, source_repos, destinations。

    Returns:
        JSON 字符串，包含操作结果或错误信息。
    """
    try:
        async with _get_client() as client:
            if params.action == "create":
                body: dict[str, Any] = {
                    "project": {
                        "metadata": {"name": params.name},
                        "spec": {},
                    },
                }
                if params.description:
                    body["project"]["spec"]["description"] = params.description
                if params.source_repos is not None:
                    body["project"]["spec"]["sourceRepos"] = params.source_repos
                if params.destinations is not None:
                    body["project"]["spec"]["destinations"] = params.destinations
                resp = await client.post("/api/v1/projects", json=body)
            elif params.action == "update":
                body = {"project": {"metadata": {"name": params.name}, "spec": {}}}
                if params.description:
                    body["project"]["spec"]["description"] = params.description
                if params.source_repos is not None:
                    body["project"]["spec"]["sourceRepos"] = params.source_repos
                if params.destinations is not None:
                    body["project"]["spec"]["destinations"] = params.destinations
                name_enc = quote(params.name, safe="")
                resp = await client.put(f"/api/v1/projects/{name_enc}", json=body)
            elif params.action == "delete":
                name_enc = quote(params.name, safe="")
                resp = await client.delete(f"/api/v1/projects/{name_enc}")
            else:
                return json.dumps({"success": False, "error": f"未知操作: {params.action}，应为 create/update/delete"})
            resp.raise_for_status()
            data = resp.json() if resp.content else {}
            return json.dumps({"success": True, "data": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("manage_project failed")
        return _handle_error(e)


async def get_resource_tree(params: GetResourceTreeInput) -> str:
    """
    获取 ArgoCD 应用的资源树。

    返回应用管理的 Kubernetes 资源的树形结构，便于了解部署拓扑。

    Args:
        params: 包含 name。

    Returns:
        JSON 字符串，包含资源树结构或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        async with _get_client() as client:
            resp = await client.get(f"/api/v1/applications/{name_enc}/resource-tree")
            resp.raise_for_status()
            data = resp.json()
            return json.dumps({"success": True, "nodes": data.get("nodes", []), "tree": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("get_resource_tree failed")
        return _handle_error(e)


async def diff_application(params: DiffApplicationInput) -> str:
    """
    对比 ArgoCD 应用的期望状态与实时状态。

    返回 live 与 desired 状态的差异，用于排查同步问题。

    Args:
        params: 包含 name。

    Returns:
        JSON 字符串，包含 ResourceDiff 列表或错误信息。
    """
    try:
        name_enc = quote(params.name, safe="")
        async with _get_client() as client:
            resp = await client.get(f"/api/v1/applications/{name_enc}/managed-resources")
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            return json.dumps({"success": True, "count": len(items), "diffs": items}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("diff_application failed")
        return _handle_error(e)


# ============== 工具注册 ==============


def register_tools(mcp: Any) -> None:
    """
    将 ArgoCD 工具注册到 FastMCP 实例。

    Args:
        mcp: FastMCP 实例
    """
    mcp.tool(
        name="create_application",
        annotations={
            "title": "创建 ArgoCD 应用",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(create_application)

    mcp.tool(
        name="sync_application",
        annotations={
            "title": "同步 ArgoCD 应用",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(sync_application)

    mcp.tool(
        name="get_application_status",
        annotations={
            "title": "获取应用状态",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_application_status)

    mcp.tool(
        name="list_applications",
        annotations={
            "title": "列出 ArgoCD 应用",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(list_applications)

    mcp.tool(
        name="delete_application",
        annotations={
            "title": "删除 ArgoCD 应用",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(delete_application)

    mcp.tool(
        name="rollback_application",
        annotations={
            "title": "回滚 ArgoCD 应用",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(rollback_application)

    mcp.tool(
        name="get_application_manifests",
        annotations={
            "title": "获取应用清单",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_application_manifests)

    mcp.tool(
        name="manage_repository",
        annotations={
            "title": "管理 ArgoCD 仓库",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(manage_repository)

    mcp.tool(
        name="manage_project",
        annotations={
            "title": "管理 ArgoCD 项目",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(manage_project)

    mcp.tool(
        name="get_resource_tree",
        annotations={
            "title": "获取应用资源树",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_resource_tree)

    mcp.tool(
        name="diff_application",
        annotations={
            "title": "对比应用期望与实时状态",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(diff_application)
