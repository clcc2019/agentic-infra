"""K8s MCP Server — operate Kubernetes clusters directly via apiserver.

Uses kubernetes Python client with multi-cluster context switching.
Provides Pod/Node/Namespace/Event/Resource CRUD plus exec and logs capabilities.
"""

import os
from mcp.server.fastmcp import FastMCP

from tools.k8s_client import K8sClientManager
from tools.pod_tools import register_pod_tools
from tools.node_tools import register_node_tools
from tools.resource_tools import register_resource_tools
from tools.namespace_tools import register_namespace_tools

mcp = FastMCP("k8s-mcp", description="Kubernetes cluster operations MCP Server (direct apiserver connection)")

k8s_manager = K8sClientManager()

register_pod_tools(mcp, k8s_manager)
register_node_tools(mcp, k8s_manager)
register_resource_tools(mcp, k8s_manager)
register_namespace_tools(mcp, k8s_manager)

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8086)
