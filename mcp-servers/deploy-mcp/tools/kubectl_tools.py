"""
kubectl 操作工具模块 - 提供 Kubernetes 资源查询、部署、管理等 MCP 工具。
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from ._command_runner import format_json_response, run_command

logger = logging.getLogger(__name__)


# --- Pydantic 输入模型 ---


class KubectlGetInput(BaseModel):
    """kubectl_get 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="资源类型，如 pods, deployments, services")
    name: str | None = Field(default=None, description="资源名称，不指定则列出该类型所有")
    namespace: str | None = Field(default=None, description="命名空间")
    output_format: str | None = Field(
        default="wide",
        description="输出格式: wide, json, yaml, name 等",
    )
    label_selector: str | None = Field(default=None, description="标签选择器，如 app=nginx")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlDescribeInput(BaseModel):
    """kubectl_describe 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="资源类型")
    name: str = Field(..., description="资源名称")
    namespace: str | None = Field(default=None, description="命名空间")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlApplyInput(BaseModel):
    """kubectl_apply 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    manifest_yaml: str = Field(..., description="YAML 格式的资源清单")
    namespace: str | None = Field(default=None, description="默认命名空间（用于无 namespace 的 manifest）")
    dry_run: str | None = Field(
        default=None,
        description="试运行模式: client 或 server",
    )
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlDeleteInput(BaseModel):
    """kubectl_delete 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="资源类型")
    name: str = Field(..., description="资源名称")
    namespace: str | None = Field(default=None, description="命名空间")
    force: bool = Field(default=False, description="强制删除")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlLogsInput(BaseModel):
    """kubectl_logs 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pod_name: str = Field(..., description="Pod 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    container: str | None = Field(default=None, description="容器名称（多容器 Pod）")
    tail_lines: int | None = Field(default=None, ge=1, le=10000, description="最后 N 行")
    since: str | None = Field(default=None, description="时间范围，如 1h, 5m")
    previous: bool = Field(default=False, description="上一实例的日志（如崩溃后）")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlExecInput(BaseModel):
    """kubectl_exec 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pod_name: str = Field(..., description="Pod 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    container: str | None = Field(default=None, description="容器名称")
    command: str = Field(..., description="要执行的命令")
    context: str | None = Field(default=None, description="Kubernetes context")


class CreateNamespaceInput(BaseModel):
    """create_namespace 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="命名空间名称")
    labels: str | None = Field(default=None, description="标签，JSON 格式如 {\"env\":\"prod\"}")
    context: str | None = Field(default=None, description="Kubernetes context")


class ManageConfigmapInput(BaseModel):
    """manage_configmap 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="操作: create, update, delete")
    name: str = Field(..., description="ConfigMap 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    data: str | None = Field(default=None, description="键值对数据，JSON 格式，如 {\"key\":\"value\"}")
    context: str | None = Field(default=None, description="Kubernetes context")


class ManageSecretInput(BaseModel):
    """manage_secret 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="操作: create, update, delete")
    name: str = Field(..., description="Secret 名称")
    namespace: str | None = Field(default=None, description="命名空间")
    data: str | None = Field(default=None, description="Base64 编码的键值对，JSON 格式")
    type: str | None = Field(default="Opaque", description="Secret 类型")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlScaleInput(BaseModel):
    """kubectl_scale 工具输入参数。"""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="资源类型，如 deployment, statefulset")
    name: str = Field(..., description="资源名称")
    namespace: str | None = Field(default=None, description="命名空间")
    replicas: int = Field(..., ge=0, description="副本数量")
    context: str | None = Field(default=None, description="Kubernetes context")


def register_kubectl_tools(mcp: FastMCP) -> None:
    """向 FastMCP 实例注册所有 kubectl 工具。"""

    @mcp.tool(
        name="kubectl_get",
        annotations={
            "title": "查询 Kubernetes 资源",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_get(params: KubectlGetInput) -> str:
        """
        查询 Kubernetes 集群中的资源。

        Args:
            params: resource_type, name, namespace, output_format, label_selector, context

        Returns:
            结构化 JSON，包含 stdout、解析后的资源（output 为 json 时）
        """
        cmd: list[str] = ["kubectl", "get", params.resource_type]
        if params.name:
            cmd.append(params.name)
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        output = params.output_format or "wide"
        cmd.extend(["-o", output])
        if params.label_selector:
            cmd.extend(["-l", params.label_selector])

        result = await run_command(*cmd, context=params.context)
        if result["success"] and output == "json" and result["stdout"]:
            try:
                result["resources"] = json.loads(result["stdout"])
            except json.JSONDecodeError:
                pass
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_describe",
        annotations={
            "title": "详细描述 Kubernetes 资源",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_describe(params: KubectlDescribeInput) -> str:
        """
        获取资源的详细描述信息。

        Args:
            params: resource_type, name, namespace, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["kubectl", "describe", params.resource_type, params.name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_apply",
        annotations={
            "title": "应用 YAML 清单",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_apply(params: KubectlApplyInput) -> str:
        """
        将 YAML 清单应用到集群（创建或更新资源）。

        Args:
            params: manifest_yaml, namespace, dry_run, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["kubectl", "apply", "-f", "-"]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.dry_run:
            cmd.extend(["--dry-run", params.dry_run])

        result = await run_command(
            *cmd,
            context=params.context,
            input_data=params.manifest_yaml,
        )
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_delete",
        annotations={
            "title": "删除 Kubernetes 资源",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def kubectl_delete(params: KubectlDeleteInput) -> str:
        """
        从集群删除指定资源。

        Args:
            params: resource_type, name, namespace, force, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["kubectl", "delete", params.resource_type, params.name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.force:
            cmd.extend(["--force", "--grace-period=0"])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_logs",
        annotations={
            "title": "获取 Pod 日志",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_logs(params: KubectlLogsInput) -> str:
        """
        获取 Pod 的容器日志。

        Args:
            params: pod_name, namespace, container, tail_lines, since, previous, context

        Returns:
            结构化 JSON，logs 字段包含日志内容
        """
        cmd: list[str] = ["kubectl", "logs", params.pod_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.container:
            cmd.extend(["-c", params.container])
        if params.tail_lines:
            cmd.extend(["--tail", str(params.tail_lines)])
        if params.since:
            cmd.extend(["--since", params.since])
        if params.previous:
            cmd.append("--previous")

        result = await run_command(*cmd, context=params.context)
        if result["success"]:
            result["logs"] = result.get("stdout", "")
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_exec",
        annotations={
            "title": "在 Pod 中执行命令",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def kubectl_exec(params: KubectlExecInput) -> str:
        """
        在 Pod 的容器中执行命令。

        Args:
            params: pod_name, namespace, container, command, context

        Returns:
            结构化 JSON，output 为命令输出
        """
        cmd_parts = shlex.split(params.command)
        cmd = ["kubectl", "exec", params.pod_name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])
        if params.container:
            cmd.extend(["-c", params.container])
        cmd.append("--")
        cmd.extend(cmd_parts)

        result = await run_command(*cmd, context=params.context)
        if result["success"]:
            result["output"] = result.get("stdout", "")
        return format_json_response(result)

    @mcp.tool(
        name="create_namespace",
        annotations={
            "title": "创建命名空间",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def create_namespace(params: CreateNamespaceInput) -> str:
        """
        创建 Kubernetes 命名空间，可选标签。

        Args:
            params: name, labels (JSON), context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = ["kubectl", "create", "namespace", params.name]
        if params.labels:
            try:
                labels = json.loads(params.labels)
                for k, v in labels.items():
                    cmd.extend(["--from-literal", f"{k}={v}"])
            except json.JSONDecodeError:
                pass
        # create namespace 不支持 --from-literal，需用 kubectl create ns name --dry-run -o yaml | kubectl label -f - key=val
        # 简化：先创建，再打标签
        result = await run_command(*cmd, context=params.context)
        if result["success"] and params.labels:
            try:
                labels = json.loads(params.labels)
                lbl_str = ",".join(f"{k}={v}" for k, v in labels.items())
                label_cmd = ["kubectl", "label", "namespace", params.name, lbl_str, "--overwrite"]
                lbl_result = await run_command(*label_cmd, context=params.context)
                if not lbl_result["success"]:
                    result["label_warning"] = lbl_result.get("error", lbl_result.get("stderr", ""))
            except json.JSONDecodeError:
                result["label_warning"] = "labels 格式无效，已跳过打标签"
        return format_json_response(result)

    @mcp.tool(
        name="manage_configmap",
        annotations={
            "title": "管理 ConfigMap",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def manage_configmap(params: ManageConfigmapInput) -> str:
        """
        创建、更新或删除 ConfigMap。

        Args:
            params: action (create/update/delete), name, namespace, data (JSON), context

        Returns:
            结构化 JSON 响应
        """
        ns_args = ["--namespace", params.namespace] if params.namespace else []
        if params.action.lower() == "delete":
            cmd = ["kubectl", "delete", "configmap", params.name] + ns_args
            result = await run_command(*cmd, context=params.context)
            return format_json_response(result)

        if not params.data:
            return format_json_response({
                "success": False,
                "error": "create/update 操作需要提供 data 参数",
            })

        try:
            data = json.loads(params.data)
        except json.JSONDecodeError:
            return format_json_response({
                "success": False,
                "error": "data 必须是有效的 JSON",
            })

        literal_args: list[str] = []
        for k, v in data.items():
            literal_args.extend(["--from-literal", f"{k}={v}"])

        if params.action.lower() == "create":
            cmd = ["kubectl", "create", "configmap", params.name] + literal_args + ns_args
        else:
            cmd = ["kubectl", "create", "configmap", params.name] + literal_args + ns_args + ["--dry-run=client", "-o", "yaml"]
            result = await run_command(*cmd, context=params.context)
            if not result["success"]:
                return format_json_response(result)
            # 使用 apply 更新
            cmd = ["kubectl", "apply", "-f", "-"]
            if params.namespace:
                cmd = ["kubectl", "apply", "-f", "-", "--namespace", params.namespace]
            result = await run_command(*cmd, context=params.context, input_data=result["stdout"])
            return format_json_response(result)

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="manage_secret",
        annotations={
            "title": "管理 Secret",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def manage_secret(params: ManageSecretInput) -> str:
        """
        创建、更新或删除 Secret。data 中的值需为 Base64 编码。

        Args:
            params: action, name, namespace, data (JSON，值为 base64), type, context

        Returns:
            结构化 JSON 响应
        """
        ns_args = ["--namespace", params.namespace] if params.namespace else []
        secret_type = params.type or "Opaque"

        if params.action.lower() == "delete":
            cmd = ["kubectl", "delete", "secret", params.name] + ns_args
            result = await run_command(*cmd, context=params.context)
            return format_json_response(result)

        if not params.data:
            return format_json_response({
                "success": False,
                "error": "create/update 操作需要提供 data 参数",
            })

        try:
            data = json.loads(params.data)
        except json.JSONDecodeError:
            return format_json_response({
                "success": False,
                "error": "data 必须是有效的 JSON",
            })

        literal_args: list[str] = []
        for k, v in data.items():
            literal_args.extend(["--from-literal", f"{k}={v}"])

        cmd = ["kubectl", "create", "secret", "generic", params.name]
        cmd.extend(["--type", secret_type])
        cmd.extend(literal_args)
        cmd.extend(ns_args)

        if params.action.lower() == "update":
            cmd.extend(["--dry-run=client", "-o", "yaml"])
            result = await run_command(*cmd, context=params.context)
            if not result["success"]:
                return format_json_response(result)
            apply_cmd = ["kubectl", "apply", "-f", "-"]
            if params.namespace:
                apply_cmd = ["kubectl", "apply", "-f", "-", "--namespace", params.namespace]
            result = await run_command(*apply_cmd, context=params.context, input_data=result["stdout"])

        else:
            result = await run_command(*cmd, context=params.context)

        return format_json_response(result)

    @mcp.tool(
        name="kubectl_scale",
        annotations={
            "title": "扩缩容 Deployment/StatefulSet",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def kubectl_scale(params: KubectlScaleInput) -> str:
        """
        缩放 Deployment、StatefulSet 等资源的副本数。

        Args:
            params: resource_type, name, namespace, replicas, context

        Returns:
            结构化 JSON 响应
        """
        cmd: list[str] = [
            "kubectl", "scale",
            params.resource_type, params.name,
            f"--replicas={params.replicas}",
        ]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)
