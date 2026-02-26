"""
ArgoCD MCP Server - FastMCP-based ArgoCD API integration service.

Provides MCP tools for creating/syncing/deleting applications, managing
repositories and projects, viewing status and resource tree, etc.

Environment variables:
    ARGOCD_SERVER: ArgoCD API address (default http://localhost:8080)
    ARGOCD_AUTH_TOKEN: Bearer auth token
    ARGOCD_INSECURE: Skip TLS verification (true/false)

Run (from mcp-servers/argocd-mcp directory):
    python server.py                    # SSE transport (default http://127.0.0.1:8000)
    uvicorn server:app --host 0.0.0.0 --port 8082  # Mount ASGI app via uvicorn
"""

from mcp.server.fastmcp import FastMCP

from tools.argocd_tools import register_tools

# Create FastMCP server instance
mcp = FastMCP("argocd-mcp-server")

# Register ArgoCD tools
register_tools(mcp)

# ASGI app for uvicorn mount
app = mcp.sse_app()

if __name__ == "__main__":
    mcp.run(transport="sse")
