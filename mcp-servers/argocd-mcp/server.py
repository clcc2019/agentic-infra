"""
ArgoCD MCP Server - 基于 FastMCP 的 ArgoCD API 集成服务。

提供创建/同步/删除应用、管理仓库和项目、查看状态与资源树等 MCP 工具。

环境变量:
    ARGOCD_SERVER: ArgoCD API 地址 (默认 http://localhost:8080)
    ARGOCD_AUTH_TOKEN: Bearer 认证 Token
    ARGOCD_INSECURE: 是否跳过 TLS 验证 (true/false)

运行方式 (在 mcp-servers/argocd-mcp 目录下):
    python server.py                    # SSE 传输 (默认 http://127.0.0.1:8000)
    uvicorn server:app --host 0.0.0.0 --port 8082  # 通过 uvicorn 挂载 ASGI 应用
"""

from mcp.server.fastmcp import FastMCP

from tools.argocd_tools import register_tools

# 创建 FastMCP 服务器实例
mcp = FastMCP("argocd-mcp-server")

# 注册 ArgoCD 工具
register_tools(mcp)

# 用于 uvicorn 挂载的 ASGI 应用
app = mcp.sse_app()

if __name__ == "__main__":
    mcp.run(transport="sse")
