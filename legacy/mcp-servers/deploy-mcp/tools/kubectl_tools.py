"""
kubectl operation tools module - MCP tools for Kubernetes resource query, deploy, management.
"""

from __future__ import annotations

import json
import logging
import shlex
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from ._command_runner import format_json_response, run_command

logger = logging.getLogger(__name__)


# --- Pydantic input models ---


class KubectlGetInput(BaseModel):
    """kubectl_get tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="Resource type, e.g. pods, deployments, services")
    name: str | None = Field(default=None, description="Resource name, omit to list all of type")
    namespace: str | None = Field(default=None, description="Namespace")
    output_format: str | None = Field(
        default="wide",
        description="Output format: wide, json, yaml, name, etc.",
    )
    label_selector: str | None = Field(default=None, description="Label selector, e.g. app=nginx")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlDescribeInput(BaseModel):
    """kubectl_describe tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="Resource type")
    name: str = Field(..., description="Resource name")
    namespace: str | None = Field(default=None, description="Namespace")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlApplyInput(BaseModel):
    """kubectl_apply tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    manifest_yaml: str = Field(..., description="YAML format resource manifest")
    namespace: str | None = Field(default=None, description="Default namespace for manifests without one")
    dry_run: str | None = Field(
        default=None,
        description="Dry-run mode: client or server",
    )
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlDeleteInput(BaseModel):
    """kubectl_delete tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="Resource type")
    name: str = Field(..., description="Resource name")
    namespace: str | None = Field(default=None, description="Namespace")
    force: bool = Field(default=False, description="Force delete")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlLogsInput(BaseModel):
    """kubectl_logs tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pod_name: str = Field(..., description="Pod name")
    namespace: str | None = Field(default=None, description="Namespace")
    container: str | None = Field(default=None, description="Container name (multi-container pods)")
    tail_lines: int | None = Field(default=None, ge=1, le=10000, description="Last N lines")
    since: str | None = Field(default=None, description="Time range, e.g. 1h, 5m")
    previous: bool = Field(default=False, description="Previous instance logs (e.g. after crash)")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlExecInput(BaseModel):
    """kubectl_exec tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pod_name: str = Field(..., description="Pod name")
    namespace: str | None = Field(default=None, description="Namespace")
    container: str | None = Field(default=None, description="Container name")
    command: str = Field(..., description="Command to execute")
    context: str | None = Field(default=None, description="Kubernetes context")


class CreateNamespaceInput(BaseModel):
    """create_namespace tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Namespace name")
    labels: str | None = Field(default=None, description="Labels, JSON format e.g. {\"env\":\"prod\"}")
    context: str | None = Field(default=None, description="Kubernetes context")


class ManageConfigmapInput(BaseModel):
    """manage_configmap tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="Action: create, update, delete")
    name: str = Field(..., description="ConfigMap name")
    namespace: str | None = Field(default=None, description="Namespace")
    data: str | None = Field(default=None, description="Key-value data, JSON format e.g. {\"key\":\"value\"}")
    context: str | None = Field(default=None, description="Kubernetes context")


class ManageSecretInput(BaseModel):
    """manage_secret tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="Action: create, update, delete")
    name: str = Field(..., description="Secret name")
    namespace: str | None = Field(default=None, description="Namespace")
    data: str | None = Field(default=None, description="Base64-encoded key-value pairs, JSON format")
    type: str | None = Field(default="Opaque", description="Secret type")
    context: str | None = Field(default=None, description="Kubernetes context")


class KubectlScaleInput(BaseModel):
    """kubectl_scale tool input params."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    resource_type: str = Field(..., description="Resource type, e.g. deployment, statefulset")
    name: str = Field(..., description="Resource name")
    namespace: str | None = Field(default=None, description="Namespace")
    replicas: int = Field(..., ge=0, description="Replica count")
    context: str | None = Field(default=None, description="Kubernetes context")


def register_kubectl_tools(mcp: FastMCP) -> None:
    """Register all kubectl tools to FastMCP instance."""

    @mcp.tool(
        name="kubectl_get",
        annotations={
            "title": "Query Kubernetes resources",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_get(params: KubectlGetInput) -> str:
        """
        Query resources in Kubernetes cluster.

        Args:
            params: resource_type, name, namespace, output_format, label_selector, context

        Returns:
            Structured JSON with stdout, parsed resources (when output is json)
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
            "title": "Describe Kubernetes resource in detail",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_describe(params: KubectlDescribeInput) -> str:
        """
        Get detailed resource description.

        Args:
            params: resource_type, name, namespace, context

        Returns:
            Structured JSON response
        """
        cmd: list[str] = ["kubectl", "describe", params.resource_type, params.name]
        if params.namespace:
            cmd.extend(["--namespace", params.namespace])

        result = await run_command(*cmd, context=params.context)
        return format_json_response(result)

    @mcp.tool(
        name="kubectl_apply",
        annotations={
            "title": "Apply YAML manifest",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_apply(params: KubectlApplyInput) -> str:
        """
        Apply YAML manifest to cluster (create or update resources).

        Args:
            params: manifest_yaml, namespace, dry_run, context

        Returns:
            Structured JSON response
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
            "title": "Delete Kubernetes resource",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
        },
    )
    async def kubectl_delete(params: KubectlDeleteInput) -> str:
        """
        Delete specified resource from cluster.

        Args:
            params: resource_type, name, namespace, force, context

        Returns:
            Structured JSON response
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
            "title": "Get Pod logs",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def kubectl_logs(params: KubectlLogsInput) -> str:
        """
        Get container logs for a Pod.

        Args:
            params: pod_name, namespace, container, tail_lines, since, previous, context

        Returns:
            Structured JSON, logs field contains log content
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
            "title": "Execute command in Pod",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def kubectl_exec(params: KubectlExecInput) -> str:
        """
        Execute command in Pod container.

        Args:
            params: pod_name, namespace, container, command, context

        Returns:
            Structured JSON, output is command output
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
            "title": "Create namespace",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
        },
    )
    async def create_namespace(params: CreateNamespaceInput) -> str:
        """
        Create Kubernetes namespace with optional labels.

        Args:
            params: name, labels (JSON), context

        Returns:
            Structured JSON response
        """
        cmd: list[str] = ["kubectl", "create", "namespace", params.name]
        if params.labels:
            try:
                labels = json.loads(params.labels)
                for k, v in labels.items():
                    cmd.extend(["--from-literal", f"{k}={v}"])
            except json.JSONDecodeError:
                pass
        # create namespace does not support --from-literal; simplified: create first, then label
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
                result["label_warning"] = "Invalid labels format, skipping labeling"
        return format_json_response(result)

    @mcp.tool(
        name="manage_configmap",
        annotations={
            "title": "Manage ConfigMap",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def manage_configmap(params: ManageConfigmapInput) -> str:
        """
        Create, update or delete ConfigMap.

        Args:
            params: action (create/update/delete), name, namespace, data (JSON), context

        Returns:
            Structured JSON response
        """
        ns_args = ["--namespace", params.namespace] if params.namespace else []
        if params.action.lower() == "delete":
            cmd = ["kubectl", "delete", "configmap", params.name] + ns_args
            result = await run_command(*cmd, context=params.context)
            return format_json_response(result)

        if not params.data:
            return format_json_response({
                "success": False,
                "error": "data parameter required for create/update",
            })

        try:
            data = json.loads(params.data)
        except json.JSONDecodeError:
            return format_json_response({
                "success": False,
                "error": "data must be valid JSON",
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
            # Use apply to update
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
            "title": "Manage Secret",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def manage_secret(params: ManageSecretInput) -> str:
        """
        Create, update or delete Secret. Values in data must be Base64 encoded.

        Args:
            params: action, name, namespace, data (JSON, base64 values), type, context

        Returns:
            Structured JSON response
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
                "error": "data parameter required for create/update",
            })

        try:
            data = json.loads(params.data)
        except json.JSONDecodeError:
            return format_json_response({
                "success": False,
                "error": "data must be valid JSON",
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
            "title": "Scale Deployment/StatefulSet",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
        },
    )
    async def kubectl_scale(params: KubectlScaleInput) -> str:
        """
        Scale replica count for Deployment, StatefulSet, etc.

        Args:
            params: resource_type, name, namespace, replicas, context

        Returns:
            Structured JSON response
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
