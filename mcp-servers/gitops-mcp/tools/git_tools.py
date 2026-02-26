"""
Git operation tools - MCP wrapper for clone, pull, commit, push, etc.

Uses asyncio.create_subprocess_exec for git commands, supports HTTPS (with token) and SSH.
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
    """Inject token into HTTPS URL for auth. SSH URL unchanged."""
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
    """Execute git command in given directory, return (returncode, stdout, stderr)."""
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


# --- Pydantic input models ---


class GitCloneInput(BaseModel):
    """git_clone input params"""

    repo_url: str = Field(..., description="Git repo URL (HTTPS or SSH)")
    branch: Optional[str] = Field(default=None, description="Branch to clone, default remote default")
    target_dir: str = Field(..., description="Local clone target directory path")
    token: Optional[str] = Field(default=None, description="HTTPS auth token, or GIT_TOKEN env var")


class GitPullInput(BaseModel):
    """git_pull input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    branch: Optional[str] = Field(default=None, description="Branch to pull, default current")


class GitCommitInput(BaseModel):
    """git_commit input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    message: str = Field(..., description="Commit message")
    files: list[str] = Field(..., description="File paths to stage and commit")


class GitPushInput(BaseModel):
    """git_push input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    branch: Optional[str] = Field(default=None, description="Branch to push, default current")
    force: bool = Field(default=False, description="Force push")


class GitStatusInput(BaseModel):
    """git_status input params"""

    repo_dir: str = Field(..., description="Local repo directory path")


class GitDiffInput(BaseModel):
    """git_diff input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    file_path: Optional[str] = Field(default=None, description="Optional, diff for specific file")


class GitLogInput(BaseModel):
    """git_log input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    count: int = Field(default=10, ge=1, le=100, description="Number of commits to show")


class GitCreateBranchInput(BaseModel):
    """git_create_branch input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    branch_name: str = Field(..., description="New branch name")
    from_branch: Optional[str] = Field(default=None, description="Base branch, default current")


class GitCheckoutInput(BaseModel):
    """git_checkout input params"""

    repo_dir: str = Field(..., description="Local repo directory path")
    branch: str = Field(..., description="Branch name to switch to")


def register_git_tools(mcp: FastMCP) -> None:
    """Register all Git tools to FastMCP instance."""

    @mcp.tool(name="git_clone")
    async def git_clone(params: GitCloneInput) -> str:
        """
        Clone Git repo to local directory.

        Supports HTTPS (token or GIT_TOKEN env var) and SSH URL.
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
            return json.dumps({"success": True, "message": f"Cloned to {params.target_dir}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_clone failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_pull")
    async def git_pull(params: GitPullInput) -> str:
        """
        Pull latest changes from remote to local.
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
        Stage specified files and create commit.
        """
        try:
            for f in params.files:
                code, _, err = await _run_git("add", f, cwd=params.repo_dir)
                if code != 0:
                    return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            code, out, err = await _run_git("commit", "-m", params.message, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err or out}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": out or "Commit successful"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_commit failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_push")
    async def git_push(params: GitPushInput) -> str:
        """
        Push local commits to remote.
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
        Get git status output for repo.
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
        Show diff between working tree and staging/commit. If file_path given, diff that file only.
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
        Show recent commit records.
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
        Create and switch to new branch.
        """
        try:
            if params.from_branch:
                await _run_git("checkout", params.from_branch, cwd=params.repo_dir)
            code, out, err = await _run_git("checkout", "-b", params.branch_name, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": f"Created and switched to branch {params.branch_name}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_create_branch failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)

    @mcp.tool(name="git_checkout")
    async def git_checkout(params: GitCheckoutInput) -> str:
        """
        Switch to specified branch.
        """
        try:
            code, out, err = await _run_git("checkout", params.branch, cwd=params.repo_dir)
            if code != 0:
                return json.dumps({"success": False, "error": err}, ensure_ascii=False, indent=2)
            return json.dumps({"success": True, "message": f"Switched to branch {params.branch}"}, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.exception("git_checkout failed")
            return json.dumps({"success": False, "error": str(e)}, ensure_ascii=False, indent=2)
