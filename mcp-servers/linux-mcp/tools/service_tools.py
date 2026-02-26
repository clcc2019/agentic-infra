"""Systemd service management tools."""

from mcp.server.fastmcp import FastMCP
from tools.ssh_client import SSHManager
from tools.security import CommandValidator


def register_service_tools(mcp: FastMCP, ssh: SSHManager, validator: CommandValidator):

    @mcp.tool()
    async def linux_list_services(host: str, state: str = "running") -> str:
        """List systemd services.

        Args:
            host: Hostname or IP
            state: Service state filter (running/failed/inactive/all)
        """
        if state == "all":
            cmd = "systemctl list-units --type=service --no-pager --no-legend"
        else:
            cmd = f"systemctl list-units --type=service --state={state} --no-pager --no-legend"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_service_status(host: str, service_name: str) -> str:
        """Get detailed service status."""
        ok, msg = validator.validate_service_name(service_name)
        if not ok:
            return f"Error: {msg}"
        cmd = f"systemctl status {service_name} --no-pager -l"
        result = await ssh.execute(host, cmd)
        return result["stdout"] or result["stderr"]

    @mcp.tool()
    async def linux_get_service_logs(host: str, service_name: str, lines: int = 50) -> str:
        """Get service logs."""
        ok, msg = validator.validate_service_name(service_name)
        if not ok:
            return f"Error: {msg}"
        cmd = f"journalctl -u {service_name} -n {lines} --no-pager"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_service_control(host: str, service_name: str, action: str) -> str:
        """Control systemd service (confirmation required).

        Args:
            host: Hostname or IP
            service_name: Service name
            action: Action (start/stop/restart/reload/enable/disable)
        """
        ok, msg = validator.validate_service_name(service_name)
        if not ok:
            return f"Error: {msg}"
        valid_actions = {"start", "stop", "restart", "reload", "enable", "disable"}
        if action not in valid_actions:
            return f"Error: invalid action '{action}'. Allowed: {valid_actions}"
        cmd = f"systemctl {action} {service_name}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        status = await ssh.execute(host, f"systemctl is-active {service_name}")
        return f"Service {service_name} {action} executed. Current state: {status['stdout'].strip()}"
