"""Namespace operation tools."""

from mcp.server.fastmcp import FastMCP
from tools.k8s_client import K8sClientManager
from kubernetes.client import V1Namespace, V1ObjectMeta


def register_namespace_tools(mcp: FastMCP, k8s: K8sClientManager):

    @mcp.tool()
    async def namespaces_list(context: str = "") -> str:
        """List all namespaces."""
        try:
            api = k8s.core_v1(context)
            nss = api.list_namespace()
            lines = []
            for ns in nss.items:
                lines.append(f"{ns.metadata.name}  Status:{ns.status.phase}")
            return "\n".join(lines) if lines else "No namespaces found"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def namespaces_create(name: str, labels: str = "", context: str = "") -> str:
        """Create a namespace.

        Args:
            name: Namespace name
            labels: Labels (key=value comma-separated, e.g. env=prod,team=infra)
            context: K8s context
        """
        try:
            api = k8s.core_v1(context)
            label_dict = {}
            if labels:
                for pair in labels.split(","):
                    k, v = pair.strip().split("=", 1)
                    label_dict[k.strip()] = v.strip()
            ns = V1Namespace(metadata=V1ObjectMeta(name=name, labels=label_dict or None))
            api.create_namespace(ns)
            return f"Namespace '{name}' created"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def namespaces_delete(name: str, context: str = "") -> str:
        """Delete a namespace (destructive operation)."""
        protected = {"default", "kube-system", "kube-public", "kube-node-lease"}
        if name in protected:
            return f"Error: cannot delete protected namespace '{name}'"
        try:
            api = k8s.core_v1(context)
            api.delete_namespace(name)
            return f"Namespace '{name}' deletion initiated"
        except Exception as e:
            return f"Error: {e}"
