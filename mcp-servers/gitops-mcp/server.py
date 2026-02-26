#!/usr/bin/env python3
"""
GitOps MCP Server - 提供 Git 操作和 Kubernetes 清单生成的 MCP 工具。

支持 Git 克隆、拉取、提交、推送等操作，以及 Helm values 更新、
ArgoCD Application/ApplicationSet 清单生成、Namespace 清单生成等。
"""

import sys
from pathlib import Path

# 确保 tools 模块可从脚本所在目录导入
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
