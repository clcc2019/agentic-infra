"""Network information tools."""

from mcp.server.fastmcp import FastMCP
from tools.ssh_client import SSHManager


def register_network_tools(mcp: FastMCP, ssh: SSHManager):

    @mcp.tool()
    async def linux_get_network_interfaces(host: str) -> str:
        """Get network interface information."""
        cmd = "ip -br addr show"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_listening_ports(host: str) -> str:
        """Get listening port list."""
        cmd = "ss -tlnp"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_network_connections(host: str, state: str = "") -> str:
        """Get network connection list.

        Args:
            host: Hostname or IP
            state: Connection state filter (established/time-wait/close-wait etc.)
        """
        cmd = "ss -tuanp"
        if state:
            cmd += f" state {state}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_check_connectivity(host: str, target: str, port: int = 0) -> str:
        """Check network connectivity.

        Args:
            host: Source host to check from
            target: Target address
            port: Target port (0=ping)
        """
        if port > 0:
            cmd = f"timeout 5 bash -c 'echo > /dev/tcp/{target}/{port}' 2>&1 && echo 'CONNECTED' || echo 'REFUSED'"
        else:
            cmd = f"ping -c 3 -W 2 {target}"
        result = await ssh.execute(host, cmd, timeout=15)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]
