"""
Git 操作工具 - 提供克隆、拉取、提交、推送等 Git 命令的 MCP 封装。

使用 asyncio.create_subprocess_exec 执行 git 命令，支持 HTTPS（含 token）和 SSH。
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


def _inject_token_into_url(url: str, token: str | None) -> str:
    """将 token 注入 HTTPS URL 以支持认证。SSH URL 保持不变。"""
    if not token or url.startswith("git@"):
        return url
    if "://" in url and "@" not in url.split("://")[1]:
        scheme, rest = url.split("://", 1)
        return f"{scheme}://{token}@{rest}"
    return url


async def _run_git(
    *args: str,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    """在指定目录执行 git 命令，返回 (returncode, stdout, stderr)。"""
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    proc = await asyncio.create_subprocess_exec(
        "git",
        *args,
        cwd=cwd,
        env=full_env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return proc.returncode or 0, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")


# --- Pydantic 输入模型 ---


class GitCloneInput(BaseModel):
    """git_clone 输入参数"""

    repo_url: str = Field(..., description="Git 仓库 URL（HTTPS 或 SSH）")
    branch: Optional[str] = Field(default=None, description="要克隆的分支，默认使用远程默认分支")
    target_dir: str = Field(..., description="本地克隆目标目录路径")
    token: Optional[str] = Field(default=None, description="HTTPS 认证 token，也可用环境变量 GIT_TOKEN")


class GitPullInput(BaseModel):
    """git_pull 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    branch: Optional[str] = Field(default=None, description="要拉取的分支，默认当前分支")


class GitCommitInput(BaseModel):
    """git_commit 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    message: str = Field(..., description="提交信息")
    files: list[str] = Field(..., description="要暂存并提交的文件路径列表")


class GitPushInput(BaseModel):
    """git_push 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    branch: Optional[str] = Field(default=None, description="要推送的分支，默认当前分支")
    force: bool = Field(default=False, description="是否强制推送")


class GitStatusInput(BaseModel):
    """git_status 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")


class GitDiffInput(BaseModel):
    """git_diff 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    file_path: Optional[str] = Field(default=None, description="可选，指定文件的 diff")


class GitLogInput(BaseModel):
    """git_log 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    count: int = Field(default=10, ge=1, le=100, description="显示的提交数量")


class GitCreateBranchInput(BaseModel):
    """git_create_branch 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    branch_name: str = Field(..., description="新分支名称")
    from_branch: Optional[str] = Field(default=None, description="基于的分支，默认当前分支")


class GitCheckoutInput(BaseModel):
    """git_checkout 输入参数"""

    repo_dir: str = Field(..., description="本地仓库目录路径")
    branch: str = Field(..., description="要切换到的分支名")


def register_git_tools(mcp: FastMCP) -> None:
    """向 FastMCP 实例注册所有 Git 工具。"""

    @mcp.tool(name="git_clone")
    async def git_clone(params: GitCloneInput) -> str:
        """
        克隆 Git 仓库到本地目录。

        支持 HTTPS（可通过 token 或 GIT_TOKEN 环境变量认证）和 SSH URL。
        """
        try:
            token = params.token or os.environ.get("GIT_TOKEN")
            url = _inject_token_into_url(params.repo_url, token)
            args = ["clone", "--depth", "1"]
            if params.branch:
                args.extend(["--branch", params.branch])
            args.extend([url, params.target_dir])
            code, out, err = await _run_git(*args)
            if code != 0:
                return json.dumps({"success": False, "error": err or out}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": f"已克隆到 {params.target_dir}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_clone failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_pull")
    async def git_pull(params: GitPullInput) -> str:
        """
        拉取远程仓库最新更改到本地。
        """
        try:
            args = ["pull"]
            if params.branch:
                args.extend(["origin", params.branch])
            code, out, err = await _run_git(*args, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err or out}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "output": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_pull failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_commit")
    async def git_commit(params: GitCommitInput) -> str:
        """
        暂存指定文件并创建提交。
        """
        try:
            for f in params.files:
                code, _, err = await _run_git("add", f, cwd=params.repo_dir)
                if code != 0:
                    return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            code, out, err = await _run_git("commit", "-m", params.message, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err or out}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": out or "提交成功"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_commit failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_push")
    async def git_push(params: GitPushInput) -> str:
        """
        将本地提交推送到远程仓库。
        """
        try:
            args = ["push"]
            if params.force:
                args.append("--force")
            if params.branch:
                args.extend(["origin", params.branch])
            code, out, err = await _run_git(*args, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err or out}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "output": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_push failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_status")
    async def git_status(params: GitStatusInput) -> str:
        """
        获取仓库的 git status 输出。
        """
        try:
            code, out, err = await _run_git("status", "--short", cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "status": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_status failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_diff")
    async def git_diff(params: GitDiffInput) -> str:
        """
        显示工作区与暂存区或提交之间的差异。若指定 file_path 则仅显示该文件的 diff。
        """
        try:
            args = ["diff"]
            if params.file_path:
                args.append(params.file_path)
            code, out, err = await _run_git(*args, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "diff": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_diff failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_log")
    async def git_log(params: GitLogInput) -> str:
        """
        显示最近若干条提交记录。
        """
        try:
            code, out, err = await _run_git("log", "-n", str(params.count), "--oneline", cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "log": out}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_log failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_create_branch")
    async def git_create_branch(params: GitCreateBranchInput) -> str:
        """
        创建并切换到新分支。
        """
        try:
            if params.from_branch:
                await _run_git("checkout", params.from_branch, cwd=params.repo_dir)
            code, out, err = await _run_git("checkout", "-b", params.branch_name, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": f"已创建并切换到分支 {params.branch_name}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_create_branch failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_checkout")
    async def git_checkout(params: GitCheckoutInput) -> str:
        """
        切换到指定分支。
        """
        try:
            code, out, err = await _run_git("checkout", params.branch, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": f"已切换到分支 {params.branch}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_checkout failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)
