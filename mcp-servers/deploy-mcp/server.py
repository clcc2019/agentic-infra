#!/usr/bin/env python3
"""
Kubernetes Deploy MCP Server - 提供 Helm 与 kubectl 操作的 MCP 工具服务。

支持通过环境变量 KUBECONFIG 指定集群配置，通过 context 参数支持多集群操作。
可独立运行：python server.py
"""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from tools.helm_tools import register_helm_tools
from tools.kubectl_tools import register_kubectl_tools

# 配置日志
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
    """启动 MCP 服务（SSE 传输）。"""
    mcp.run(transport="sse")


if __name__ == "__main__":
    main()
