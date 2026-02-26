"""Generic resource operation tools (Dynamic Client)."""

import json
import yaml as _yaml
from mcp.server.fastmcp import FastMCP
from tools.k8s_client import K8sClientManager


def register_resource_tools(mcp: FastMCP, k8s: K8sClientManager):

    @mcp.tool()
    async def resources_get(api_version: str, kind: str, name: str, namespace: str = "", context: str = "") -> str:
        """Get any K8s resource.

        Args:
            api_version: API version (e.g. v1, apps/v1)
            kind: Resource type (e.g. Deployment, Service, ConfigMap)
            name: Resource name
            namespace: Namespace (leave empty for cluster-scoped resources)
            context: K8s context
        """
        try:
            dc = k8s.dynamic(context)
            resource = dc.resources.get(api_version=api_version, kind=kind)
            if namespace:
                obj = resource.get(name=name, namespace=namespace)
            else:
                obj = resource.get(name=name)
            return json.dumps(obj.to_dict(), indent=2, default=str)
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def resources_list(
        api_version: str, kind: str, namespace: str = "", label_selector: str = "", context: str = ""
    ) -> str:
        """List K8s resources."""
        try:
            dc = k8s.dynamic(context)
            resource = dc.resources.get(api_version=api_version, kind=kind)
            kwargs = {}
            if label_selector:
                kwargs["label_selector"] = label_selector
            if namespace:
                items = resource.get(namespace=namespace, **kwargs)
            else:
                items = resource.get(**kwargs)
            names = [
                f"{item.metadata.namespace or '-'}/{item.metadata.name}"
                for item in items.items
            ]
            return "\n".join(names) if names else "No resources found"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def resources_apply(manifest: str, context: str = "") -> str:
        """Apply K8s resource manifest (YAML/JSON, similar to kubectl apply).

        Args:
            manifest: Resource manifest in YAML or JSON format
            context: K8s context
        """
        try:
            docs = list(_yaml.safe_load_all(manifest))
            results = []
            dc = k8s.dynamic(context)
            for doc in docs:
                if not doc:
                    continue
                api_version = doc.get("apiVersion", "v1")
                kind = doc.get("kind", "")
                name = doc.get("metadata", {}).get("name", "")
                namespace = doc.get("metadata", {}).get("namespace", "")
                resource = dc.resources.get(api_version=api_version, kind=kind)
                try:
                    if namespace:
                        resource.get(name=name, namespace=namespace)
                        resource.patch(body=doc, namespace=namespace, name=name, content_type="application/merge-patch+json")
                        results.append(f"Updated {kind}/{name} in {namespace}")
                    else:
                        resource.get(name=name)
                        resource.patch(body=doc, name=name, content_type="application/merge-patch+json")
                        results.append(f"Updated {kind}/{name}")
                except Exception:
                    if namespace:
                        resource.create(body=doc, namespace=namespace)
                        results.append(f"Created {kind}/{name} in {namespace}")
                    else:
                        resource.create(body=doc)
                        results.append(f"Created {kind}/{name}")
            return "\n".join(results)
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def resources_delete(
        api_version: str, kind: str, name: str, namespace: str = "", context: str = ""
    ) -> str:
        """Delete a K8s resource."""
        try:
            dc = k8s.dynamic(context)
            resource = dc.resources.get(api_version=api_version, kind=kind)
            if namespace:
                resource.delete(name=name, namespace=namespace)
            else:
                resource.delete(name=name)
            return f"Deleted {kind}/{name}"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def resources_scale(
        kind: str, name: str, namespace: str, replicas: int, context: str = ""
    ) -> str:
        """Scale Deployment/StatefulSet.

        Args:
            kind: Deployment or StatefulSet
            name: Resource name
            namespace: Namespace
            replicas: Target replica count
            context: K8s context
        """
        try:
            api = k8s.apps_v1(context)
            body = {"spec": {"replicas": replicas}}
            if kind.lower() == "deployment":
                api.patch_namespaced_deployment_scale(name, namespace, body)
            elif kind.lower() in ("statefulset", "sts"):
                api.patch_namespaced_stateful_set_scale(name, namespace, body)
            else:
                return f"Error: unsupported kind '{kind}' for scale"
            return f"Scaled {kind}/{name} in {namespace} to {replicas} replicas"
        except Exception as e:
            return f"Error: {e}"
