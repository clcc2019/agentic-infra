"""Linux MCP Server — manage remote Linux hosts via SSH.

Provides system info collection, process management, service management,
log viewing, command execution, and more. Designed with command whitelist
and security validation (inspired by xops-mcp linux_ops module).
"""

import os
from mcp.server.fastmcp import FastMCP

from tools.ssh_client import SSHManager
from tools.security import CommandValidator
from tools.system_tools import register_system_tools
from tools.service_tools import register_service_tools
from tools.network_tools import register_network_tools
from tools.exec_tools import register_exec_tools

mcp = FastMCP("linux-mcp", description="Linux host operations MCP Server (SSH)")

ssh_manager = SSHManager()
validator = CommandValidator()

register_system_tools(mcp, ssh_manager)
register_service_tools(mcp, ssh_manager, validator)
register_network_tools(mcp, ssh_manager)
register_exec_tools(mcp, ssh_manager, validator)

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8085)
