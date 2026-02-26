"""
清单生成工具 - 提供 Helm values 更新、ArgoCD Application/ApplicationSet、
Namespace 清单生成及 Helm 模板渲染等 MCP 工具。
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

import yaml
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


def _set_nested(data: dict[str, Any], path: str, value: Any) -> None:
    """
    按点分隔路径设置嵌套字典的值，如 "server.resources.requests.memory"。
    中间缺失的键会自动创建为 dict。
    """
    parts = path.split(".")
    current = data
    for part in parts[:-1]:
        if part not in current or not isinstance(current.get(part), dict):
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


def _flatten_helm_values(values: dict[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    """将嵌套 dict 展平为 (dotted_key, str_value) 列表，用于 ArgoCD helm parameters。"""
    result: list[tuple[str, str]] = []
    for k, v in values.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            result.extend(_flatten_helm_values(v, key))
        else:
            result.append((key, json.dumps(v) if isinstance(v, (dict, list)) else str(v)))
    return result


def _get_values_path(repo_dir: str, chart_path: str) -> Path:
    """返回 values.yaml 的完整路径。chart_path 可能是 chart 目录或 chart/values.yaml。"""
    base = Path(repo_dir) / chart_path
    if base.is_file():
        return base
    return base / "values.yaml"


# --- Pydantic 输入模型 ---


class UpdateHelmValuesInput(BaseModel):
    """update_helm_values 输入参数"""

    repo_dir: str = Field(..., description="仓库根目录路径")
    chart_path: str = Field(..., description="Chart 路径，如 charts/myapp 或 charts/myapp/values.yaml")
    updates: dict[str, Any] = Field(
        ...,
        description="要更新的键路径与值，如 {\"server.resources.requests.memory\": \"512Mi\"}",
    )


class CreateArgoCDApplicationInput(BaseModel):
    """create_argocd_application 输入参数"""

    name: str = Field(..., description="Application 名称")
    project: str = Field(default="default", description="ArgoCD Project")
    repo_url: str = Field(..., description="Git 仓库 URL")
    path: str = Field(..., description="清单路径")
    revision: str = Field(default="HEAD", description="Git 引用（分支/tag/commit）")
    destination_server: str = Field(default="https://kubernetes.default.svc", description="目标集群 API server")
    destination_namespace: str = Field(..., description="目标命名空间")
    sync_policy: Optional[dict[str, Any]] = Field(default=None, description="同步策略，如 automated, prune 等")
    helm_values: Optional[dict[str, Any]] = Field(default=None, description="Helm values 覆盖")


class CreateArgoCDApplicationSetInput(BaseModel):
    """create_argocd_applicationset 输入参数"""

    name: str = Field(..., description="ApplicationSet 名称")
    project: str = Field(default="default", description="ArgoCD Project")
    generators: list[dict[str, Any]] = Field(..., description="生成器列表，如 List/Cluster/Matrix")
    template: dict[str, Any] = Field(..., description="Application 模板")


class CreateNamespaceManifestInput(BaseModel):
    """create_namespace_manifest 输入参数"""

    name: str = Field(..., description="Namespace 名称")
    labels: Optional[dict[str, str]] = Field(default=None, description="标签")
    annotations: Optional[dict[str, str]] = Field(default=None, description="注解")


class RenderHelmTemplateInput(BaseModel):
    """render_helm_template 输入参数"""

    chart_path: str = Field(..., description="Chart 路径（本地目录）")
    release_name: str = Field(..., description="Release 名称")
    namespace: str = Field(default="default", description="命名空间")
    values: Optional[dict[str, Any]] = Field(default=None, description="Values 覆盖")


def register_manifest_tools(mcp: FastMCP) -> None:
    """向 FastMCP 实例注册所有清单生成工具。"""

    @mcp.tool(name="update_helm_values")
    async def update_helm_values(params: UpdateHelmValuesInput) -> str:
        """
        更新 Helm values.yaml 中指定路径的值，支持嵌套键如 server.resources.requests.memory。
        保持原有 YAML 结构，仅修改指定路径。
        """
        try:
            values_path = _get_values_path(params.repo_dir, params.chart_path)
            if not values_path.exists():
                return json.dumps({"success": False, "error": f"文件不存在: {values_path}"}, ensure_ascii=False, indent=2)
            with open(values_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            for path, value in params.updates.items():
                _set_nested(data, path, value)
            with open(values_path, "w", encoding="utf-8") as f:
                yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            return json.dumps({"success": True, "path": str(values_path), "updates": params.updates}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("update_helm_values failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="create_argocd_application")
    async def create_argocd_application(params: CreateArgoCDApplicationInput) -> str:
        """
        生成 ArgoCD Application YAML 清单。
        """
        try:
            spec: dict[str, Any] = {
                "project": params.project,
                "source": {
                    "repoURL": params.repo_url,
                    "path": params.path,
                    "targetRevision": params.revision,
                },
                "destination": {
                    "server": params.destination_server,
                    "namespace": params.destination_namespace,
                },
            }
            if params.helm_values:
                spec["source"]["helm"] = {"parameters": []}
                for name, value in _flatten_helm_values(params.helm_values):
                    spec["source"]["helm"]["parameters"].append({"name": name, "value": value})
            if params.sync_policy:
                spec["syncPolicy"] = params.sync_policy
            app = {
                "apiVersion": "argoproj.io/v1alpha1",
                "kind": "Application",
                "metadata": {"name": params.name},
                "spec": spec,
            }
            out = yaml.dump(app, default_flow_style=False, allow_unicode=True, sort_keys=False)
            return json.dumps({"success": True, "manifest": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("create_argocd_application failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="create_argocd_applicationset")
    async def create_argocd_applicationset(params: CreateArgoCDApplicationSetInput) -> str:
        """
        生成 ArgoCD ApplicationSet YAML 清单。
        """
        try:
            appset = {
                "apiVersion": "argoproj.io/v1alpha1",
                "kind": "ApplicationSet",
                "metadata": {"name": params.name},
                "spec": {
                    "generators": params.generators,
                    "template": params.template,
                },
            }
            out = yaml.dump(appset, default_flow_style=False, allow_unicode=True, sort_keys=False)
            return json.dumps({"success": True, "manifest": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("create_argocd_applicationset failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="create_namespace_manifest")
    async def create_namespace_manifest(params: CreateNamespaceManifestInput) -> str:
        """
        生成 Kubernetes Namespace YAML 清单。
        """
        try:
            ns: dict[str, Any] = {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": params.name},
            }
            if params.labels:
                ns["metadata"]["labels"] = params.labels
            if params.annotations:
                ns["metadata"]["annotations"] = params.annotations
            out = yaml.dump(ns, default_flow_style=False, allow_unicode=True, sort_keys=False)
            return json.dumps({"success": True, "manifest": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("create_namespace_manifest failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="render_helm_template")
    async def render_helm_template(params: RenderHelmTemplateInput) -> str:
        """
        本地渲染 Helm chart 模板，不连接集群。
        """
        try:
            args = ["helm", "template", params.release_name, params.chart_path, "--namespace", params.namespace]
            if params.values:
                import tempfile
                with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as tf:
                    yaml.dump(params.values, tf, default_flow_style=False, allow_unicode=True)
                    tf.flush()
                    args.extend(["-f", tf.name])
                try:
                    proc = await asyncio.create_subprocess_exec(
                        *args,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    stdout, stderr = await proc.communicate()
                    out_str = stdout.decode("utf-8", errors="replace")
                    err_str = stderr.decode("utf-8", errors="replace")
                finally:
                    os.unlink(tf.name)
            else:
                proc = await asyncio.create_subprocess_exec(
                    *args,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
                out_str = stdout.decode("utf-8", errors="replace")
                err_str = stderr.decode("utf-8", errors="replace")
            if proc.returncode != 0:
                return json.dumps({"success": False, "error": err_str or out_str}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "manifest": out_str}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("render_helm_template failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)
