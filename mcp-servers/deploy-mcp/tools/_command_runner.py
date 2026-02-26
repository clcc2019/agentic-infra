"""
命令执行工具模块 - 用于异步执行 helm 和 kubectl 命令。

提供统一的命令执行、错误处理和 JSON 响应格式化。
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
    异步执行 Shell 命令并返回结构化结果。

    Args:
        *args: 命令及其参数，如 ('helm', 'install', 'my-release', 'bitnami/nginx')
        context: 可选的 Kubernetes context，用于多集群场景 (--context)
        timeout: 命令超时时间（秒）
        input_data: 可选的 stdin 输入数据（如 YAML manifest）

    Returns:
        包含 success, stdout, stderr, return_code, error 的 JSON 格式字典
    """
    cmd = list(args)
    env = os.environ.copy()

    # 支持 KUBECONFIG 环境变量
    kubeconfig = env.get("KUBECONFIG")
    if kubeconfig:
        env["KUBECONFIG"] = kubeconfig

    # 注入 context 参数以支持多集群
    if context:
        if cmd[0] == "helm":
            # helm 使用 --kube-context
            cmd.insert(1, "--kube-context")
            cmd.insert(2, context)
        elif cmd[0] == "kubectl":
            # kubectl 使用 --context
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
            result["error"] = stderr_str or stdout_str or f"命令退出码: {proc.returncode}"
            logger.warning("Command failed: %s", result["error"])

        return result

    except asyncio.TimeoutError:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": "",
            "error": f"命令执行超时 ({timeout} 秒)",
        }
    except FileNotFoundError as e:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": str(e),
            "error": f"命令未找到: {cmd[0]}. 请确保已安装并加入 PATH",
        }
    except Exception as e:
        logger.exception("Unexpected error executing command")
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": str(e),
            "error": f"执行异常: {type(e).__name__}: {e}",
        }


def format_json_response(data: dict[str, Any]) -> str:
    """
    将结果格式化为 JSON 字符串。

    Args:
        data: 要序列化的字典

    Returns:
        格式化的 JSON 字符串
    """
    return json.dumps(data, ensure_ascii=False, indent=2)
