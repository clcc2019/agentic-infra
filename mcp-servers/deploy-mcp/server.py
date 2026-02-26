#!/usr/bin/env python3
"""
Kubernetes Deploy MCP Server - MCP tool service for Helm and kubectl operations.

Supports KUBECONFIG env var for cluster config, context param for multi-cluster.
Run standalone: python server.py
"""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from tools.helm_tools import register_helm_tools
from tools.kubectl_tools import register_kubectl_tools

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    "deploy-mcp-server",
    json_response=True,
)

register_helm_tools(mcp)
register_kubectl_tools(mcp)


def main() -> None:
    """Start MCP service (SSE transport)."""
    mcp.run(transport="sse")


if __name__ == "__main__":
    main()
