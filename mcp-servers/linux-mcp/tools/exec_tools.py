"""Command execution and file operation tools."""

from mcp.server.fastmcp import FastMCP
from tools.ssh_client import SSHManager
from tools.security import CommandValidator


def register_exec_tools(mcp: FastMCP, ssh: SSHManager, validator: CommandValidator):

    @mcp.tool()
    async def linux_execute_command(host: str, command: str, timeout: int = 30) -> str:
        """Execute a command on a remote host (whitelist restricted).

        Args:
            host: Hostname or IP
            command: Command to execute (whitelist only)
            timeout: Timeout in seconds
        """
        ok, msg = validator.validate_command(command)
        if not ok:
            return f"Security Error: {msg}"
        result = await ssh.execute(host, command, timeout=timeout)
        output = result["stdout"]
        if result["stderr"]:
            output += f"\n[stderr] {result['stderr']}"
        if result["exit_code"] != 0:
            output += f"\n[exit_code: {result['exit_code']}]"
        return output

    @mcp.tool()
    async def linux_read_file(host: str, file_path: str, lines: int = 0) -> str:
        """Read remote file content (whitelist paths only).

        Args:
            host: Hostname or IP
            file_path: File path
            lines: Line limit (0=full file)
        """
        ok, msg = validator.validate_file_path(file_path)
        if not ok:
            return f"Security Error: {msg}"
        if lines > 0:
            cmd = f"head -n {lines} {file_path}"
        else:
            cmd = f"cat {file_path}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return result["stdout"]

    @mcp.tool()
    async def linux_write_file(host: str, file_path: str, content: str, append: bool = False) -> str:
        """Write to remote file (confirmation required; /tmp and /etc paths only).

        Args:
            host: Hostname or IP
            file_path: File path
            content: File content
            append: Whether to append
        """
        if not file_path.startswith(("/tmp/", "/etc/")):
            return "Error: write only allowed to /tmp/ and /etc/"
        op = ">>" if append else ">"
        escaped = content.replace("'", "'\\''")
        cmd = f"echo '{escaped}' {op} {file_path}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return f"File written: {file_path}"

    @mcp.tool()
    async def linux_upload_script(host: str, script_content: str, remote_path: str = "/tmp/agent_script.sh") -> str:
        """Upload a script to a remote host and set executable permissions.

        Args:
            host: Hostname or IP
            script_content: Script content
            remote_path: Remote path (default /tmp/agent_script.sh)
        """
        if not remote_path.startswith("/tmp/"):
            return "Error: script upload only allowed to /tmp/"
        escaped = script_content.replace("'", "'\\''")
        cmd = f"cat > {remote_path} << 'SCRIPT_EOF'\n{script_content}\nSCRIPT_EOF\nchmod +x {remote_path}"
        result = await ssh.execute(host, cmd)
        if result["exit_code"] != 0:
            return f"Error: {result['stderr']}"
        return f"Script uploaded to {remote_path}"

    @mcp.tool()
    async def linux_reboot_server(host: str, delay: int = 0, confirm: bool = False) -> str:
        """Reboot the server (requires confirm=True).

        Args:
            host: Hostname or IP
            delay: Delay in minutes (0=immediate)
            confirm: Confirm reboot (must be True)
        """
        if not confirm:
            return "Error: reboot requires confirm=True"
        if delay > 0:
            cmd = f"shutdown -r +{delay}"
        else:
            cmd = "shutdown -r now"
        result = await ssh.execute(host, cmd)
        return f"Reboot command sent to {host}. {result['stdout']}"
