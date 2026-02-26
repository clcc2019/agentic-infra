#!/usr/bin/env python3
"""
GitOps MCP Server - MCP tools for Git operations and Kubernetes manifest generation.

Supports Git clone, pull, commit, push, etc., plus Helm values updates,
ArgoCD Application/ApplicationSet manifest generation, Namespace manifest generation.
"""

import sys
from pathlib import Path

# Ensure tools module is importable from script directory
_script_dir = Path(__file__).resolve().parent
if str(_script_dir) not in sys.path:
    sys.path.insert(0, str(_script_dir))

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("gitops-mcp-server")

from tools.git_tools import register_git_tools
from tools.manifest_tools import register_manifest_tools

register_git_tools(mcp)
register_manifest_tools(mcp)

if __name__ == "__main__":
    mcp.run(transport="sse")
