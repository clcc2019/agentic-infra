"""
Manifest generation tools - MCP tools for Helm values update, ArgoCD
Application/ApplicationSet, Namespace manifest generation, Helm template rendering.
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
    Set nested dict value by dot-separated path, e.g. server.resources.requests.memory.
    Missing intermediate keys are created as dict.
    """
    parts = path.split(".")
    current = data
    for part in parts[:-1]:
        if part not in current or not isinstance(current.get(part), dict):
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


def _flatten_helm_values(values: dict[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    """Flatten nested dict to (dotted_key, str_value) list for ArgoCD helm parameters."""
    result: list[tuple[str, str]] = []
    for k, v in values.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            result.extend(_flatten_helm_values(v, key))
        else:
            result.append((key, json.dumps(v) if isinstance(v, (dict, list)) else str(v)))
    return result


def _get_values_path(repo_dir: str, chart_path: str) -> Path:
    """Return full path to values.yaml. chart_path may be chart dir or chart/values.yaml."""
    base = Path(repo_dir) / chart_path
    if base.is_file():
        return base
    return base / "values.yaml"


# --- Pydantic input models ---


class UpdateHelmValuesInput(BaseModel):
    """update_helm_values input params"""

    repo_dir: str = Field(..., description="Repo root path")
    chart_path: str = Field(..., description="Chart path, e.g. charts/myapp or charts/myapp/values.yaml")
    updates: dict[str, Any] = Field(
        ...,
        description="Key path and value to update, e.g. {\"server.resources.requests.memory\": \"512Mi\"}",
    )


class CreateArgoCDApplicationInput(BaseModel):
    """create_argocd_application input params"""

    name: str = Field(..., description="Application name")
    project: str = Field(default="default", description="ArgoCD Project")
    repo_url: str = Field(..., description="Git repo URL")
    path: str = Field(..., description="Manifest path")
    revision: str = Field(default="HEAD", description="Git ref (branch/tag/commit)")
    destination_server: str = Field(default="https://kubernetes.default.svc", description="Target cluster API server")
    destination_namespace: str = Field(..., description="Target namespace")
    sync_policy: Optional[dict[str, Any]] = Field(default=None, description="Sync policy, e.g. automated, prune")
    helm_values: Optional[dict[str, Any]] = Field(default=None, description="Helm values override")


class CreateArgoCDApplicationSetInput(BaseModel):
    """create_argocd_applicationset input params"""

    name: str = Field(..., description="ApplicationSet name")
    project: str = Field(default="default", description="ArgoCD Project")
    generators: list[dict[str, Any]] = Field(..., description="Generator list, e.g. List/Cluster/Matrix")
    template: dict[str, Any] = Field(..., description="Application template")


class CreateNamespaceManifestInput(BaseModel):
    """create_namespace_manifest input params"""

    name: str = Field(..., description="Namespace name")
    labels: Optional[dict[str, str]] = Field(default=None, description="Labels")
    annotations: Optional[dict[str, str]] = Field(default=None, description="Annotations")


class RenderHelmTemplateInput(BaseModel):
    """render_helm_template input params"""

    chart_path: str = Field(..., description="Chart path (local directory)")
    release_name: str = Field(..., description="Release name")
    namespace: str = Field(default="default", description="Namespace")
    values: Optional[dict[str, Any]] = Field(default=None, description="Values override")


def register_manifest_tools(mcp: FastMCP) -> None:
    """Register all manifest generation tools to FastMCP instance."""

    @mcp.tool(name="update_helm_values")
    async def update_helm_values(params: UpdateHelmValuesInput) -> str:
        """
        Update value at specified path in Helm values.yaml, supports nested keys like server.resources.requests.memory.
        Preserves YAML structure, only modifies specified path.
        """
        try:
            values_path = _get_values_path(params.repo_dir, params.chart_path)
            if not values_path.exists():
                return json.dumps({"success": False, "error": f"File does not exist: {values_path}"}, ensure_ascii=False, indent=2)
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
        Generate ArgoCD Application YAML manifest.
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
        Generate ArgoCD ApplicationSet YAML manifest.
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
        Generate Kubernetes Namespace YAML manifest.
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
        Render Helm chart template locally, no cluster connection.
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
