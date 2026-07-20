"""Node operation tools."""

import json
from mcp.server.fastmcp import FastMCP
from tools.k8s_client import K8sClientManager


def register_node_tools(mcp: FastMCP, k8s: K8sClientManager):

    @mcp.tool()
    async def nodes_list(label_selector: str = "", context: str = "") -> str:
        """List cluster nodes."""
        try:
            api = k8s.core_v1(context)
            kwargs = {}
            if label_selector:
                kwargs["label_selector"] = label_selector
            nodes = api.list_node(**kwargs)
            lines = []
            for node in nodes.items:
                ready = "Unknown"
                for cond in (node.status.conditions or []):
                    if cond.type == "Ready":
                        ready = cond.status
                roles = []
                for label, _ in (node.metadata.labels or {}).items():
                    if "node-role.kubernetes.io/" in label:
                        roles.append(label.split("/")[-1])
                alloc = node.status.allocatable or {}
                lines.append(
                    f"{node.metadata.name}  Ready:{ready}  "
                    f"Roles:{','.join(roles) or 'worker'}  "
                    f"CPU:{alloc.get('cpu', '?')}  Mem:{alloc.get('memory', '?')}  "
                    f"Version:{node.status.node_info.kubelet_version if node.status.node_info else '?'}"
                )
            return "\n".join(lines) if lines else "No nodes found"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def nodes_get(name: str, context: str = "") -> str:
        """Get node details."""
        try:
            api = k8s.core_v1(context)
            node = api.read_node(name)
            info = {
                "name": node.metadata.name,
                "labels": dict(node.metadata.labels or {}),
                "taints": [
                    {"key": t.key, "value": t.value, "effect": t.effect}
                    for t in (node.spec.taints or [])
                ],
                "conditions": [
                    {"type": c.type, "status": c.status, "reason": c.reason or ""}
                    for c in (node.status.conditions or [])
                ],
                "capacity": dict(node.status.capacity or {}),
                "allocatable": dict(node.status.allocatable or {}),
                "node_info": {
                    "os": node.status.node_info.os_image if node.status.node_info else "",
                    "kernel": node.status.node_info.kernel_version if node.status.node_info else "",
                    "container_runtime": node.status.node_info.container_runtime_version if node.status.node_info else "",
                    "kubelet_version": node.status.node_info.kubelet_version if node.status.node_info else "",
                },
                "addresses": [
                    {"type": a.type, "address": a.address}
                    for a in (node.status.addresses or [])
                ],
            }
            return json.dumps(info, indent=2, default=str)
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def nodes_cordon(name: str, context: str = "") -> str:
        """Mark node as unschedulable (cordon)."""
        try:
            api = k8s.core_v1(context)
            body = {"spec": {"unschedulable": True}}
            api.patch_node(name, body)
            return f"Node {name} cordoned (unschedulable)"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def nodes_uncordon(name: str, context: str = "") -> str:
        """Restore node schedulability (uncordon)."""
        try:
            api = k8s.core_v1(context)
            body = {"spec": {"unschedulable": False}}
            api.patch_node(name, body)
            return f"Node {name} uncordoned (schedulable)"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def k8s_list_contexts() -> str:
        """List all available K8s cluster contexts."""
        contexts = k8s.list_contexts()
        default = k8s.default_context()
        lines = ["Available K8s contexts:"]
        for ctx in contexts:
            marker = " (default)" if ctx == default else ""
            lines.append(f"  - {ctx}{marker}")
        return "\n".join(lines)
