"""System information collection tools."""

from mcp.server.fastmcp import FastMCP
from tools.ssh_client import SSHManager


def register_system_tools(mcp: FastMCP, ssh: SSHManager):

    @mcp.tool()
    async def linux_get_system_info(host: str) -> str:
        """Get basic system info (OS, kernel, hostname, uptime).

        Args:
            host: Hostname or IP (must be configured in LINUX_HOSTS or directly SSH-able)
        """
        cmd = "hostnamectl 2>/dev/null; echo '---'; uname -a; echo '---'; uptime"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_cpu_info(host: str) -> str:
        """Get CPU info and load."""
        cmd = "lscpu 2>/dev/null | head -20; echo '---'; cat /proc/loadavg"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_memory_info(host: str) -> str:
        """Get memory and Swap usage."""
        cmd = "free -h"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_disk_usage(host: str) -> str:
        """Get disk usage."""
        cmd = "df -hT | grep -v tmpfs | grep -v devtmpfs"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_list_processes(host: str, limit: int = 20, sort_by: str = "cpu") -> str:
        """List processes (sorted by CPU or memory).

        Args:
            host: Hostname or IP
            limit: Number to return (default 20)
            sort_by: Sort by cpu or mem
        """
        sort_col = "-%cpu" if sort_by == "cpu" else "-%mem"
        cmd = f"ps aux --sort={sort_col} | head -n {limit + 1}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_get_journal_logs(
        host: str,
        lines: int = 100,
        priority: str = "",
        since: str = "",
        grep: str = "",
        unit: str = "",
    ) -> str:
        """Query journalctl system logs.

        Args:
            host: Hostname or IP
            lines: Number of lines to return
            priority: Log level (emerg/alert/crit/err/warning/notice/info/debug)
            since: Start time (e.g. '1 hour ago', '2024-01-01')
            grep: Filter keyword
            unit: Systemd unit name
        """
        cmd = f"journalctl -n {lines} --no-pager"
        if priority:
            cmd += f" -p {priority}"
        if since:
            cmd += f' --since="{since}"'
        if unit:
            cmd += f" -u {unit}"
        if grep:
            cmd += f" | grep -i '{grep}'"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_read_log_file(host: str, file_path: str, lines: int = 100, grep: str = "") -> str:
        """Read log file (whitelist paths only).

        Args:
            host: Hostname or IP
            file_path: Log file path (e.g. /var/log/messages)
            lines: Tail line count
            grep: Filter keyword
        """
        from tools.security import CommandValidator
        v = CommandValidator()
        ok, msg = v.validate_file_path(file_path)
        if not ok:
            return f"Error: {msg}"
        cmd = f"tail -n {lines} {file_path}"
        if grep:
            cmd += f" | grep -i '{grep}'"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_list_block_devices(host: str) -> str:
        """List block devices."""
        cmd = "lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_list_hosts() -> str:
        """List all configured Linux hosts."""
        hosts = ssh.list_hosts()
        if not hosts:
            return "No hosts configured. Set LINUX_HOSTS env var."
        lines = ["Configured hosts:"]
        for h in hosts:
            lines.append(f"  - {h['name']}: {h['user']}@{h['host']}:{h['port']}")
        return "\n".join(lines)
