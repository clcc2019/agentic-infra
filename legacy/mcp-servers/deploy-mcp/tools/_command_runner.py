"""
Command execution tools module - async execution of helm and kubectl commands.

Provides unified command execution, error handling and JSON response formatting.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


async def run_command(
    *args: str,
    context: str | None = None,
    timeout: int | float = 300,
    input_data: str | None = None,
) -> dict[str, Any]:
    """
    Execute shell command asynchronously and return structured result.

    Args:
        *args: Command and args, e.g. ('helm', 'install', 'my-release', 'bitnami/nginx')
        context: Optional Kubernetes context for multi-cluster (--context)
        timeout: Command timeout in seconds
        input_data: Optional stdin input (e.g. YAML manifest)

    Returns:
        Dict with success, stdout, stderr, return_code, error
    """
    cmd = list(args)
    env = os.environ.copy()

    # Support KUBECONFIG env var
    kubeconfig = env.get("KUBECONFIG")
    if kubeconfig:
        env["KUBECONFIG"] = kubeconfig

    # Inject context param for multi-cluster
    if context:
        if cmd[0] == "helm":
            # helm uses --kube-context
            cmd.insert(1, "--kube-context")
            cmd.insert(2, context)
        elif cmd[0] == "kubectl":
            # kubectl uses --context
            cmd.insert(1, "--context")
            cmd.insert(2, context)

    try:
        logger.debug("Executing: %s", " ".join(cmd))
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            stdin=asyncio.subprocess.PIPE if input_data else None,
        )

        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(input=input_data.encode() if input_data else None),
            timeout=timeout,
        )

        stdout_str = stdout_bytes.decode("utf-8", errors="replace").strip()
        stderr_str = stderr_bytes.decode("utf-8", errors="replace").strip()

        result: dict[str, Any] = {
            "success": proc.returncode == 0,
            "return_code": proc.returncode or 0,
            "stdout": stdout_str,
            "stderr": stderr_str,
        }

        if not result["success"]:
            result["error"] = stderr_str or stdout_str or f"Command exit code: {proc.returncode}"
            logger.warning("Command failed: %s", result["error"])

        return result

    except asyncio.TimeoutError:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": "",
            "error": f"Command timeout ({timeout} seconds)",
        }
    except FileNotFoundError as e:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": str(e),
            "error": f"Command not found: {cmd[0]}. Ensure it is installed and in PATH",
        }
    except Exception as e:
        logger.exception("Unexpected error executing command")
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": str(e),
            "error": f"Execution error: {type(e).__name__}: {e}",
        }


def format_json_response(data: dict[str, Any]) -> str:
    """
    Format result as JSON string.

    Args:
        data: Dict to serialize

    Returns:
        Formatted JSON string
    """
    return json.dumps(data, ensure_ascii=False, indent=2)
