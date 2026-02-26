"""
Helm operation tools module - MCP tools for Helm chart install, upgrade, rollback, etc.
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
    """Flatten nested dict to helm --set format key=value list."""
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
    """Build --set argument list from values."""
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


# --- Pydantic input models ---


class HelmInstallInput(BaseModel):
    """helm_install tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    chart: str = Field(..., description="Chart name or path, e.g. bitnami/nginx")
    namespace: str | None = Field(default=None, description="Target namespace")
    repo_url: str | None = Field(default=None, description="Helm repo URL")
    version: str | None = Field(default=None, description="Chart version")
    values: str | None = Field(default=None, description="Values override, JSON format")
    create_namespace: bool = Field(default=True, description="Create namespace if not exists")
    wait: bool = Field(default=True, description="Wait for pods ready")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="Wait timeout seconds")
    dry_run: bool = Field(default=False, description="Simulate only")
    context: str | None = Field(default=None, description="Kubernetes context (multi-cluster)")


class HelmUpgradeInput(BaseModel):
    """helm_upgrade tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    chart: str = Field(..., description="Chart name or path")
    namespace: str | None = Field(default=None, description="Target namespace")
    repo_url: str | None = Field(default=None, description="Helm repo URL")
    version: str | None = Field(default=None, description="Chart version")
    values: str | None = Field(default=None, description="Values override, JSON format")
    install: bool = Field(default=True, description="Install if not exists")
    wait: bool = Field(default=True, description="Wait for pods ready")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="Wait timeout seconds")
    dry_run: bool = Field(default=False, description="Simulate only")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmRollbackInput(BaseModel):
    """helm_rollback tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    namespace: str | None = Field(default=None, description="Namespace")
    revision: int | None = Field(default=None, ge=0, description="Revision to rollback to, default previous")
    wait: bool = Field(default=True, description="Wait for ready")
    timeout: int | None = Field(default=None, ge=1, le=3600, description="Timeout seconds")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmUninstallInput(BaseModel):
    """helm_uninstall tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    namespace: str | None = Field(default=None, description="Namespace")
    keep_history: bool = Field(default=False, description="Keep history")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmListInput(BaseModel):
    """helm_list tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    namespace: str | None = Field(default=None, description="Limit to namespace")
    all_namespaces: bool = Field(default=False, description="List all namespaces")
    filter: str | None = Field(default=None, description="Filter by name, supports regex")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmStatusInput(BaseModel):
    """helm_status tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    namespace: str | None = Field(default=None, description="Namespace")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmHistoryInput(BaseModel):
    """helm_history tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    namespace: str | None = Field(default=None, description="Namespace")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmGetValuesInput(BaseModel):
    """helm_get_values tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    release_name: str = Field(..., description="Release name")
    namespace: str | None = Field(default=None, description="Namespace")
    all_values: bool = Field(default=False, description="Include computed values")
    context: str | None = Field(default=None, description="Kubernetes context")


class HelmRepoAddInput(BaseModel):
    """helm_repo_add tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Repo name")
    url: str = Field(..., description="Repo URL")
    context: str | None = Field(default=None, description="Kubernetes context (usually not needed for helm repo)")


class HelmRepoUpdateInput(BaseModel):
    """helm_repo_update tool input params (no required fields)."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class HelmSearchInput(BaseModel):
    """helm_search tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    keyword: str = Field(..., description="Search keyword")
    repo: str | None = Field(default=None, description="Limit to repo")
    context: str | None = Field(default=None, description="Kubernetes context")


def register_helm_tools(mcp: FastMCP) -> None:
    """Register all Helm tools to FastMCP instance."""

    @mcp.tool(
        name="helm_install",
        annotations={
            "title": "Install Helm Chart",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_install(params: HelmInstallInput) -> str:
        """
        Install Helm Chart to Kubernetes cluster.

        Args:
            params: release_name, chart, namespace, repo_url, version,
                    values, create_namespace, wait, timeout, dry_run, context

        Returns:
            Structured JSON with success, stdout, stderr, error (on failure)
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
            "title": "Upgrade Helm Release",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_upgrade(params: HelmUpgradeInput) -> str:
        """
        Upgrade Helm Release to new version or update config.

        Args:
            params: release_name, chart, namespace, repo_url, version, values,
                    install, wait, timeout, dry_run, context

        Returns:
            Structured JSON response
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
            "title": "Rollback Helm Release",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def helm_rollback(params: HelmRollbackInput) -> str:
        """
        Rollback Helm Release to specified or previous version.

        Args:
            params: release_name, namespace, revision, wait, timeout, context

        Returns:
            Structured JSON response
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
            "title": "Uninstall Helm Release",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def helm_uninstall(params: HelmUninstallInput) -> str:
        """
        Uninstall Helm Release from cluster.

        Args:
            params: release_name, namespace, keep_history, context

        Returns:
            Structured JSON response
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
            "title": "List Helm Releases",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_list(params: HelmListInput) -> str:
        """
        List Helm Releases, filterable by namespace and name.

        Args:
            params: namespace, all_namespaces, filter, context

        Returns:
            Structured JSON with releases list and stdout/stderr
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
            "title": "Query Helm Release status",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_status(params: HelmStatusInput) -> str:
        """
        Get detailed status of specified Helm Release.

        Args:
            params: release_name, namespace, context

        Returns:
            Structured JSON response
        """
        cmd: list[str] = ["helm", "status", params.release_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="helm_history",
        annotations={
            "title": "Helm Release version history",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_history(params: HelmHistoryInput) -> str:
        """
        Get Helm Release revision history.

        Args:
            params: release_name, namespace, context

        Returns:
            Structured JSON response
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
            "title": "Get Helm Release current values",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_get_values(params: HelmGetValuesInput) -> str:
        """
        Get current values config of installed Release.

        Args:
            params: release_name, namespace, all_values, context

        Returns:
            Structured JSON with values content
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
            "title": "Add Helm repository",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_repo_add(params: HelmRepoAddInput) -> str:
        """
        Add Helm Chart repository.

        Args:
            params: name, url

        Returns:
            Structured JSON response
        """
        cmd: list[str] = ["helm", "repo", "add", params.name, params.url]
        result = await run_command(*cmd)
        return format_json_response(result)

    @mcp.tool(
        name="helm_repo_update",
        annotations={
            "title": "Update Helm repository index",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def helm_repo_update(params: HelmRepoUpdateInput) -> str:
        """
        Update added Helm repository index.

        Returns:
            Structured JSON response
        """
        result = await run_command("helm", "repo", "update")
        return format_json_response(result)

    @mcp.tool(
        name="helm_search",
        annotations={
            "title": "Search Helm Charts",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def helm_search(params: HelmSearchInput) -> str:
        """
        Search Charts in Helm repositories.

        Args:
            params: keyword, repo, context

        Returns:
            Structured JSON with matching charts list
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
