"""Pod operation tools."""

import json
from mcp.server.fastmcp import FastMCP
from tools.k8s_client import K8sClientManager
from kubernetes.stream import stream


def register_pod_tools(mcp: FastMCP, k8s: K8sClientManager):

    @mcp.tool()
    async def pods_list(namespace: str = "default", label_selector: str = "", context: str = "") -> str:
        """List pods.

        Args:
            namespace: Namespace (default=default namespace, all=all namespaces)
            label_selector: Label filter (e.g. app=nginx)
            context: K8s context (empty=default)
        """
        try:
            api = k8s.core_v1(context)
            kwargs = {}
            if label_selector:
                kwargs["label_selector"] = label_selector
            if namespace == "all":
                pods = api.list_pod_for_all_namespaces(**kwargs)
            else:
                pods = api.list_namespaced_pod(namespace, **kwargs)
            lines = []
            for pod in pods.items:
                containers = [c.name for c in pod.spec.containers]
                ready = sum(1 for cs in (pod.status.container_statuses or []) if cs.ready)
                total = len(containers)
                restarts = sum(cs.restart_count for cs in (pod.status.container_statuses or []))
                lines.append(
                    f"{pod.metadata.namespace}/{pod.metadata.name}  "
                    f"Status:{pod.status.phase}  Ready:{ready}/{total}  "
                    f"Restarts:{restarts}  Node:{pod.spec.node_name or '-'}"
                )
            return "\n".join(lines) if lines else "No pods found"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def pods_get(namespace: str, name: str, context: str = "") -> str:
        """Get pod details."""
        try:
            api = k8s.core_v1(context)
            pod = api.read_namespaced_pod(name, namespace)
            info = {
                "name": pod.metadata.name,
                "namespace": pod.metadata.namespace,
                "phase": pod.status.phase,
                "node": pod.spec.node_name,
                "ip": pod.status.pod_ip,
                "containers": [],
                "conditions": [],
            }
            for c in pod.spec.containers:
                cinfo = {"name": c.name, "image": c.image}
                if c.resources and c.resources.limits:
                    cinfo["limits"] = dict(c.resources.limits)
                if c.resources and c.resources.requests:
                    cinfo["requests"] = dict(c.resources.requests)
                info["containers"].append(cinfo)
            for cond in (pod.status.conditions or []):
                info["conditions"].append({"type": cond.type, "status": cond.status, "reason": cond.reason or ""})
            if pod.status.container_statuses:
                info["container_statuses"] = []
                for cs in pod.status.container_statuses:
                    info["container_statuses"].append({
                        "name": cs.name, "ready": cs.ready,
                        "restart_count": cs.restart_count,
                        "state": str(cs.state),
                    })
            return json.dumps(info, indent=2, default=str)
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def pods_logs(
        namespace: str, name: str, container: str = "", tail_lines: int = 100, previous: bool = False, context: str = ""
    ) -> str:
        """Get pod logs.

        Args:
            namespace: Namespace
            name: Pod name
            container: Container name (required for multi-container pods)
            tail_lines: Number of tail lines
            previous: Fetch previous container logs (for crash analysis)
            context: K8s context
        """
        try:
            api = k8s.core_v1(context)
            kwargs = {"tail_lines": tail_lines, "previous": previous}
            if container:
                kwargs["container"] = container
            logs = api.read_namespaced_pod_log(name, namespace, **kwargs)
            return logs if logs else "(empty logs)"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def pods_delete(namespace: str, name: str, context: str = "") -> str:
        """Delete a pod."""
        try:
            api = k8s.core_v1(context)
            api.delete_namespaced_pod(name, namespace)
            return f"Pod {namespace}/{name} deleted"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def pods_exec(
        namespace: str, name: str, command: str, container: str = "", context: str = ""
    ) -> str:
        """Execute a command in a pod.

        Args:
            namespace: Namespace
            name: Pod name
            command: Command to execute (e.g. ls /app)
            container: Container name
            context: K8s context
        """
        try:
            api = k8s.core_v1(context)
            cmd = command.split()
            kwargs = {
                "command": cmd, "stderr": True, "stdout": True,
                "stdin": False, "tty": False,
            }
            if container:
                kwargs["container"] = container
            resp = stream(api.connect_get_namespaced_pod_exec, name, namespace, **kwargs)
            return resp if resp else "(no output)"
        except Exception as e:
            return f"Error: {e}"

    @mcp.tool()
    async def events_list(namespace: str = "default", context: str = "") -> str:
        """List cluster events."""
        try:
            api = k8s.core_v1(context)
            if namespace == "all":
                events = api.list_event_for_all_namespaces()
            else:
                events = api.list_namespaced_event(namespace)
            lines = []
            for ev in sorted(events.items, key=lambda e: e.last_timestamp or e.event_time or "", reverse=True)[:50]:
                ts = ev.last_timestamp or ev.event_time or ""
                lines.append(
                    f"[{ev.type}] {ts}  {ev.involved_object.kind}/{ev.involved_object.name}  "
                    f"Reason:{ev.reason}  {ev.message}"
                )
            return "\n".join(lines) if lines else "No events found"
        except Exception as e:
            return f"Error: {e}"
