"""
ArgoCD MCP tool implementation.

Provides a complete toolset for interacting with ArgoCD API, including
application management, sync, repository and project management.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field

# Configure logging
logger = logging.getLogger(__name__)

# Environment variables
ARGOCD_SERVER = os.environ.get("ARGOCD_SERVER", "http://localhost:8080").rstrip("/")
ARGOCD_AUTH_TOKEN = os.environ.get("ARGOCD_AUTH_TOKEN", "")
ARGOCD_INSECURE = os.environ.get("ARGOCD_INSECURE", "false").lower() in ("true", "1", "yes")

# HTTP client default config
DEFAULT_TIMEOUT = 60.0


def _get_headers() -> dict[str, str]:
    """Get API request headers including auth info."""
    headers = {"Content-Type": "application/json"}
    if ARGOCD_AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {ARGOCD_AUTH_TOKEN}"
    return headers


def _get_client() -> httpx.AsyncClient:
    """Create configured httpx async client."""
    return httpx.AsyncClient(
        base_url=ARGOCD_SERVER,
        headers=_get_headers(),
        timeout=DEFAULT_TIMEOUT,
        verify=not ARGOCD_INSECURE,
    )


def _handle_error(e: Exception) -> str:
    """Unified API error formatting."""
    if isinstance(e, httpx.HTTPStatusError):
        status = e.response.status_code
        try:
            body = e.response.json()
        except Exception:
            body = e.response.text
        if status == 404:
            return json.dumps({"success": False, "error": "Resource not found, please check the name."})
        elif status == 403:
            return json.dumps({"success": False, "error": "Insufficient permissions to access this resource."})
        elif status == 401:
            return json.dumps({"success": False, "error": "Authentication failed, please check ARGOCD_AUTH_TOKEN."})
        elif status == 422:
            return json.dumps({"success": False, "error": f"Request validation failed: {body}"})
        return json.dumps({"success": False, "error": f"API request failed (HTTP {status})", "details": str(body)})
    elif isinstance(e, httpx.TimeoutException):
        return json.dumps({"success": False, "error": "Request timeout, please retry later."})
    elif isinstance(e, httpx.ConnectError):
        return json.dumps({"success": False, "error": f"Connection failed: {str(e)}. Please check ARGOCD_SERVER."})
    return json.dumps({"success": False, "error": f"Unexpected error: {type(e).__name__}: {str(e)}"})


# ============== Pydantic input models ==============


class CreateApplicationInput(BaseModel):
    """Input params for creating ArgoCD application."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1, max_length=253)
    project: str = Field(default="default", description="Project name")
    repo_url: str = Field(..., description="Git/Helm repo URL")
    target_revision: str = Field(default="HEAD", description="Target branch/tag/commit")
    path: str = Field(default=".", description="Path in repo")
    destination_server: str = Field(default="https://kubernetes.default.svc", description="Target cluster API server")
    destination_namespace: str = Field(default="default", description="Target namespace")
    sync_policy: Optional[str] = Field(
        default=None,
        description="Sync policy: automated or manual, empty=manual",
    )
    helm_values: Optional[str] = Field(
        default=None,
        description="Helm values JSON string, Helm apps only",
    )


class SyncApplicationInput(BaseModel):
    """Input params for syncing ArgoCD application."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)
    prune: bool = Field(default=False, description="Delete resources not defined in Git")
    dry_run: bool = Field(default=False, description="Dry-run mode (no actual apply)")
    force: bool = Field(default=False, description="Force sync")


class GetApplicationStatusInput(BaseModel):
    """Input params for getting application status."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)


class ListApplicationsInput(BaseModel):
    """Input params for listing applications."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    project: Optional[str] = Field(default=None, description="Filter by project")
    namespace: Optional[str] = Field(default=None, description="Filter by application namespace")


class DeleteApplicationInput(BaseModel):
    """Input params for deleting application."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)
    cascade: bool = Field(default=False, description="Cascade delete managed resources")


class RollbackApplicationInput(BaseModel):
    """Input params for rolling back application."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)
    revision_id: str = Field(..., description="History revision ID to rollback to")


class GetApplicationManifestsInput(BaseModel):
    """Input params for getting application rendered manifests."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)
    revision: Optional[str] = Field(default=None, description="Specific revision, default=current")


class ManageRepositoryInput(BaseModel):
    """Input params for managing repository."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="Action: add, update, delete")
    repo_url: str = Field(..., description="Repo URL")
    username: Optional[str] = Field(default=None, description="Username (HTTPS)")
    password: Optional[str] = Field(default=None, description="Password (HTTPS)")
    ssh_key: Optional[str] = Field(default=None, description="SSH private key content")
    type: Optional[str] = Field(default="git", description="Type: git or helm")


class ManageProjectInput(BaseModel):
    """Input params for managing project."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(..., description="Action: create, update, delete")
    name: str = Field(..., description="Project name", min_length=1)
    description: Optional[str] = Field(default=None, description="Project description")
    source_repos: Optional[list[str]] = Field(default=None, description="Allowed source repo URLs, * = all")
    destinations: Optional[list[dict[str, str]]] = Field(
        default=None,
        description="Allowed deployment targets, each with server and namespace",
    )


class GetResourceTreeInput(BaseModel):
    """Input params for getting resource tree."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)


class DiffApplicationInput(BaseModel):
    """Input params for diffing application."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., description="Application name", min_length=1)


# ============== Tool function implementations ==============


async def create_application(params: CreateApplicationInput) -> str:
    """
    Create ArgoCD application.

    Creates a new ArgoCD Application resource from the specified Git/Helm repo,
    path and target cluster. Supports automated or manual sync policy.

    Args:
        params: Contains name, project, repo_url, target_revision, path, destination_server,
                destination_namespace, sync_policy, helm_values, etc.

    Returns:
        JSON string with creation result or error info.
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
                return json.dumps({"success": False, "error": "helm_values must be valid JSON"})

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
    Sync ArgoCD application.

    Syncs desired state (defined in Git) to target cluster. Supports prune (remove
    excess resources), dry_run (preview), and force (overwrite) options.

    Args:
        params: Contains name, prune, dry_run, force.

    Returns:
        JSON string with sync result or error info.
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
    Get ArgoCD application health and sync status.

    Returns key info like Health Status, Sync Status, last sync time, etc.

    Args:
        params: Contains name.

    Returns:
        JSON string with health, sync, revision status info.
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
    List ArgoCD applications.

    Supports filtering by project and namespace. Returns all visible apps when no params.

    Args:
        params: Contains project, namespace (optional).

    Returns:
        JSON string with applications list and summary info.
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
    Delete ArgoCD application.

    Removes application from ArgoCD. When cascade=True, also deletes managed cluster resources.

    Args:
        params: Contains name, cascade.

    Returns:
        JSON string with deletion result or error info.
    """
    try:
        name_enc = quote(params.name, safe="")
        query_params = {"cascade": str(params.cascade).lower()}
        async with _get_client() as client:
            resp = await client.request(
                "DELETE", f"/api/v1/applications/{name_enc}", params=query_params
            )
            resp.raise_for_status()
            return json.dumps({"success": True, "message": f"Application {params.name} deleted"}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("delete_application failed")
        return _handle_error(e)


async def rollback_application(params: RollbackApplicationInput) -> str:
    """
    Rollback ArgoCD application to a specified history revision.

    Rolls back to a previous sync revision. revision_id can be obtained from application history.

    Args:
        params: Contains name, revision_id.

    Returns:
        JSON string with rollback result or error info.
    """
    try:
        name_enc = quote(params.name, safe="")
        try:
            rev_id = int(params.revision_id)
        except ValueError:
            return json.dumps({"success": False, "error": "revision_id must be a number"})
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
    Get ArgoCD application rendered manifests.

    Returns ArgoCD-rendered Kubernetes resource manifests (YAML/JSON). Can specify revision.

    Args:
        params: Contains name, revision (optional).

    Returns:
        JSON string with manifests or error info.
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
    Manage ArgoCD repository (add/update/delete).

    Supports adding, updating, deleting Git and Helm repos with HTTPS or SSH auth.

    Args:
        params: Contains action(add/update/delete), repo_url, username, password, ssh_key, type.

    Returns:
        JSON string with operation result or error info.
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
                return json.dumps({"success": False, "error": f"Unknown action: {params.action}, should be add/update/delete"})
            resp.raise_for_status()
            data = resp.json() if resp.content else {}
            return json.dumps({"success": True, "data": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("manage_repository failed")
        return _handle_error(e)


async def manage_project(params: ManageProjectInput) -> str:
    """
    Manage ArgoCD project (create/update/delete).

    ArgoCD Project controls which repos and target clusters applications can use.

    Args:
        params: Contains action(create/update/delete), name, description, source_repos, destinations.

    Returns:
        JSON string with operation result or error info.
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
                return json.dumps({"success": False, "error": f"Unknown action: {params.action}, should be create/update/delete"})
            resp.raise_for_status()
            data = resp.json() if resp.content else {}
            return json.dumps({"success": True, "data": data}, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.exception("manage_project failed")
        return _handle_error(e)


async def get_resource_tree(params: GetResourceTreeInput) -> str:
    """
    Get ArgoCD application resource tree.

    Returns tree structure of Kubernetes resources managed by the application for deployment topology.

    Args:
        params: Contains name.

    Returns:
        JSON string with resource tree structure or error info.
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
    Diff ArgoCD application desired vs live state.

    Returns differences between live and desired state for sync troubleshooting.

    Args:
        params: Contains name.

    Returns:
        JSON string with ResourceDiff list or error info.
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


# ============== Tool registration ==============


def register_tools(mcp: Any) -> None:
    """
    Register ArgoCD tools to FastMCP instance.

    Args:
        mcp: FastMCP instance
    """
    mcp.tool(
        name="create_application",
        annotations={
            "title": "Create ArgoCD application",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(create_application)

    mcp.tool(
        name="sync_application",
        annotations={
            "title": "Sync ArgoCD application",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(sync_application)

    mcp.tool(
        name="get_application_status",
        annotations={
            "title": "Get application status",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_application_status)

    mcp.tool(
        name="list_applications",
        annotations={
            "title": "List ArgoCD applications",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(list_applications)

    mcp.tool(
        name="delete_application",
        annotations={
            "title": "Delete ArgoCD application",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(delete_application)

    mcp.tool(
        name="rollback_application",
        annotations={
            "title": "Rollback ArgoCD application",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(rollback_application)

    mcp.tool(
        name="get_application_manifests",
        annotations={
            "title": "Get application manifests",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_application_manifests)

    mcp.tool(
        name="manage_repository",
        annotations={
            "title": "Manage ArgoCD repository",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(manage_repository)

    mcp.tool(
        name="manage_project",
        annotations={
            "title": "Manage ArgoCD project",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True,
        },
    )(manage_project)

    mcp.tool(
        name="get_resource_tree",
        annotations={
            "title": "Get application resource tree",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(get_resource_tree)

    mcp.tool(
        name="diff_application",
        annotations={
            "title": "Diff application desired vs live state",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )(diff_application)
