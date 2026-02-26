"""
Helm 操作工具模块 - 提供 Helm 图表安装、升级、回滚等 MCP 工具。
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from ._command_runner import format_json_response, run_command

logger = logging.getLogger(__name__)


def _flatten_values(values: dict[str, Any], prefix: str = "") -> list[str]:
    """将嵌套字典展平为 helm --set 格式的 key=value 列表。"""
    result: list[str] = []
    for k, v in values.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict) and not any(isinstance(x, (dict, list)) for x in v.values()):
            result.extend(_flatten_values(v, key))
        else:
            if isinstance(v, bool):
                result.append(f"{key}={str(v).lower()}")
            elif isinstance(v, (list, dict)):
                result.append(f"{key}={json.dumps(v)}")
            else:
                result.append(f"{key}={v}")
    return result


def _build_set_args(values: str | dict | None) -> list[str]:
    """根据 values 构建 --set 参数列表。"""
    if not values:
        return []
    if isinstance(values, str):
        try:
            values = json.loads(values)
        except json.JSONDecodeError:
            return []
    if not isinstance(values, dict):
        return []
    args: list[str] = []
    for item in _flatten_values(values):
        args.extend(["--set", item])
    return args


# --- Pydantic 输入模型 ---


class HelmInstallInput(BaseModel):
    """helm_install 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    chart: str = Field(..., description="Chart 名称或路径，如 bitnami/nginx")
    namespace: str | None = Field(default=None, description="目标命名空间")
    repo_url: str | None = Field(default=None, description="Helm 仓库 URL")
    version: str | None = Field(default=None, description="Chart 版本")
    values: str | None = Field(default=None, description="Values 覆盖，JSON 格式")
    create_namespace: bool = Field(default=True, description="命名空间不存在时是否创建")
    wait: bool = Field(default=True, description="是否等待 Pod 就绪")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="等待超时秒数")
    dry_run: bool = Field(default=False, description="仅模拟执行")
    context: str | None = Field(default=None, description="Kubernetes context（多集群）")


class HelmUpgradeInput(BaseModel):
    """helm_upgrade 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    chart: str = Field(..., description="Chart 名称或路径")
    namespace: str | None = Field(default=None, description="目标命名空间")
    repo_url: str | None = Field(default=None, description="Helm 仓库 URL")
    version: str | None = Field(default=None, description="Chart 版本")
    values: str | None = Field(default=None, description="Values 覆盖，JSON 格式")
    install: bool = Field(default=True, description="不存在时是否安装")
    wait: bool = Field(default=True, description="是否等待 Pod 就绪")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="等待超时秒数")
    dry_run: bool = Field(default=False, description="仅模拟执行")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmRollbackInput(BaseModel):
    """helm_rollback 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    revision: int | None = Field(default=None, ge=0, description="回滚到的版本号，默认上一版")
    wait: bool = Field(default=True, description="是否等待就绪")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="超时秒数")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmUninstallInput(BaseModel):
    """helm_uninstall 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    keep_history: bool = Field(default=False, description="是否保留历史记录")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmListInput(BaseModel):
    """helm_list 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    namespace: str | None = Field(default=None, description="限定命名空间")
    all_namespaces: bool = Field(default=False, description="是否列出所有命名空间")
    filter: str | None = Field(default=None, description="按名称过滤，支持正则")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmStatusInput(BaseModel):
    """helm_status 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmHistoryInput(BaseModel):
    """helm_history 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmGetValuesInput(BaseModel):
    """helm_get_values 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    all_values: bool = Field(default=False, description="是否包含 computed values")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmRepoAddInput(BaseModel):
    """helm_repo_add 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="仓库名称")
    url: str = Field(..., description="仓库 URL")
    context: str | None = Field(default=None, description="Kubernetes context（helm repo 通常不需要）")


class HelmRepoUpdateInput(BaseModel):
    """helm_repo_update 工具输入参数（无必填项）。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class HelmSearchInput(BaseModel):
    """helm_search 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    keyword: str = Field(..., description="搜索关键词")
    repo: str | None = Field(default=None, description="限定仓库")
    context: str | None = Field(default=None, description="Kubernetes context")


def register_helm_tools(mcp: FastMCP) -> None:
    """向 FastMCP 实例注册所有 Helm 工具。"""

    @mcp.tool(
        name="helm_install",
        annotations={
            "title": "安装 Helm Chart",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_install(params: HelmInstallInput) -> str:
        """
        安装 Helm Chart 到 Kubernetes 集群。

        Args:
            params: 包含 release_name, chart, namespace, repo_url, version,
                    values, create_namespace, wait, timeout, dry_run, context

        Returns:
            结构化 JSON，包含 success, stdout, stderr, error（失败时）
        """
        cmd: list[str] = ["helm", "install", params.release_name, params.chart]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.repo_url:
            cmd.extend(["--repo", params.repo_url])
        if params.version:
            cmd.extend(["--version", params.version])
        if params.create_namespace:
            cmd.append("--create-namespace")
        if params.wait:
            cmd.append("--wait")
        if params.timeout:
            cmd.extend(["--timeout", str(params.timeout) + "s"])
        if params.dry_run:
            cmd.extend(["--dry-run", "--debug"])
        cmd.extend(_build_set_args(params.values))

        result = await run_command(
            *cmd,
            context=params.context,
            timeout=params.timeout or 300,
        )
        return format_json_response(result)

    @mcp.tool(
        name="helm_upgrade",
        annotations={
            "title": "升级 Helm Release",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_upgrade(params: HelmUpgradeInput) -> str:
        """
        升级 Helm Release 到新版本或更新配置。

        Args:
            params: release_name, chart, namespace, repo_url, version, values,
                    install, wait, timeout, dry_run, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "upgrade", params.release_name, params.chart]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.repo_url:
            cmd.extend(["--repo", params.repo_url])
        if params.version:
            cmd.extend(["--version", params.version])
        if params.install:
            cmd.append("--install")
        if params.wait:
            cmd.append("--wait")
        if params.timeout:
            cmd.extend(["--timeout", str(params.timeout) + "s"])
        if params.dry_run:
            cmd.extend(["--dry-run", "--debug"])
        cmd.extend(_build_set_args(params.values))

        result = await run_command(
            *cmd,
            context=params.context,
            timeout=params.timeout or 300,
        )
        return format_json_response(result)

    @mcp.tool(
        name="helm_rollback",
        annotations={
            "title": "回滚 Helm Release",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def helm_rollback(params: HelmRollbackInput) -> str:
        """
        将 Helm Release 回滚到指定或上一版本。

        Args:
            params: release_name, namespace, revision, wait, timeout, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "rollback", params.release_name]
        if params.revision is not None:
            cmd.append(str(params.revision))
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.wait:
            cmd.append("--wait")
        if params.timeout:
            cmd.extend(["--timeout", str(params.timeout) + "s"])

        result = await run_command(
            *cmd,
            context=params.context,
            timeout=params.timeout or 300,
        )
        return format_json_response(result)

    @mcp.tool(
        name="helm_uninstall",
        annotations={
            "title": "卸载 Helm Release",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def helm_uninstall(params: HelmUninstallInput) -> str:
        """
        从集群中卸载 Helm Release。

        Args:
            params: release_name, namespace, keep_history, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "uninstall", params.release_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.keep_history:
            cmd.append("--keep-history")

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="helm_list",
        annotations={
            "title": "列出 Helm Releases",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_list(params: HelmListInput) -> str:
        """
        列出 Helm Releases，可按命名空间和名称过滤。

        Args:
            params: namespace, all_namespaces, filter, context

        Returns:
            结构化 JSON，包含 releases 列表及 stdout/stderr
        """
        cmd: list[str] = ["helm", "list", "-o", "json"]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.all_namespaces:
            cmd.append("-A")
        if params.filter:
            cmd.extend(["-f", params.filter])

        result = await run_command(*cmd, context=params.context)
        if result["success"] and result["stdout"]:
            try:
                releases = json.loads(result["stdout"])
                result["releases"] = releases
            except json.JSONDecodeError:
                pass
        return format_json_response(result)

    @mcp.tool(
        name="helm_status",
        annotations={
            "title": "查询 Helm Release 状态",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_status(params: HelmStatusInput) -> str:
        """
        获取指定 Helm Release 的详细状态。

        Args:
            params: release_name, namespace, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "status", params.release_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="helm_history",
        annotations={
            "title": "Helm Release 版本历史",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_history(params: HelmHistoryInput) -> str:
        """
        获取 Helm Release 的修订历史。

        Args:
            params: release_name, namespace, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "history", params.release_name, "-o", "json"]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        if result["success"] and result["stdout"]:
            try:
                history = json.loads(result["stdout"])
                result["history"] = history
            except json.JSONDecodeError:
                pass
        return format_json_response(result)

    @mcp.tool(
        name="helm_get_values",
        annotations={
            "title": "获取 Helm Release 当前 Values",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_get_values(params: HelmGetValuesInput) -> str:
        """
        获取已安装 Release 的当前 values 配置。

        Args:
            params: release_name, namespace, all_values, context

        Returns:
            结构化 JSON，包含 values 内容
        """
        cmd: list[str] = ["helm", "get", "values", params.release_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.all_values:
            cmd.append("--all")

        result = await run_command(*cmd, context=params.context)
        if result["success"] and result["stdout"]:
            try:
                vals = json.loads(result["stdout"]) if result["stdout"].strip() else {}
                result["values"] = vals
            except json.JSONDecodeError:
                result["values"] = result["stdout"]
        return format_json_response(result)

    @mcp.tool(
        name="helm_repo_add",
        annotations={
            "title": "添加 Helm 仓库",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_repo_add(params: HelmRepoAddInput) -> str:
        """
        添加 Helm Chart 仓库。

        Args:
            params: name, url

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["helm", "repo", "add", params.name, params.url]
        result = await run_command(*cmd)
        return format_json_response(result)

    @mcp.tool(
        name="helm_repo_update",
        annotations={
            "title": "更新 Helm 仓库索引",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_repo_update(params: HelmRepoUpdateInput) -> str:
        """
        更新已添加的 Helm 仓库索引。

        Returns:
            结构化 JSON 响应
        """
        result = await run_command("helm", "repo", "update")
        return format_json_response(result)

    @mcp.tool(
        name="helm_search",
        annotations={
            "title": "搜索 Helm Charts",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_search(params: HelmSearchInput) -> str:
        """
        在 Helm 仓库中搜索 Charts。

        Args:
            params: keyword, repo, context

        Returns:
            结构化 JSON，包含匹配的 charts 列表
        """
        cmd: list[str] = ["helm", "search", "repo", params.keyword, "-o", "json"]
        if params.repo:
            cmd.extend(["--repo", params.repo])

        result = await run_command(*cmd, context=params.context)
        if result["success"] and result["stdout"]:
            try:
                result["charts"] = json.loads(result["stdout"])
            except json.JSONDecodeError:
                pass
        return format_json_response(result)
