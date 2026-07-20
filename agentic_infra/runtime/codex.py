from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from enum import StrEnum
from typing import Any

from agentic_infra.config import Settings
from agentic_infra.skills import Skill, SkillRegistry

logger = logging.getLogger(__name__)


class RunMode(StrEnum):
    PLAN = "plan"
    APPLY = "apply"


class CodexRuntimeError(RuntimeError):
    pass


class CodexRuntime:
    """Run Codex CLI as the project's only agent runtime."""

    def __init__(self, config: Settings, skills: SkillRegistry) -> None:
        self.config = config
        self.skills = skills
        self._semaphore = asyncio.Semaphore(config.codex_max_concurrent_runs)

    def select_skills(self, prompt: str) -> list[Skill]:
        return self.skills.match(prompt, self.config.max_matched_skills)

    def build_prompt(
        self,
        user_prompt: str,
        selected_skills: list[Skill],
        mode: RunMode = RunMode.PLAN,
        target: str = "",
    ) -> str:
        skill_lines = "\n".join(f"- ${skill.name}: {skill.instructions_path}" for skill in selected_skills)
        if not skill_lines:
            skill_lines = (
                "- No skill matched. Inspect the available skills under the configured skills directory if needed."
            )
        target_hint = (
            f"\nRequested surface: {target}. Treat it only as task context, not as another agent.\n" if target else ""
        )
        mode_instruction = (
            "This is PLAN mode. You may run read-only inspection commands, but do not change files, Git, hosts, "
            "clusters, cloud resources, or external services. Return a proposed change and rollback plan when "
            "mutation is needed."
            if mode is RunMode.PLAN
            else "This is APPLY mode. The API recorded approval for the exact user request below. Execute only "
            "that scope; "
            "inspect first, preserve evidence, and stop if the target or rollback path is ambiguous."
        )
        return f"""You are the built-in Agentic Infra operator running through Codex CLI.

Use repository skills for domain workflows and invoke infrastructure tools through their native CLIs:
kubectl, helm, argocd, git, ssh, curl, and skill scripts. Do not use Agno or MCP. Start with
read-only inspection. Keep the target cluster/context explicit. Never expose credentials or kubeconfig
contents. Before a destructive or externally mutating operation, verify that the requested scope is
explicitly approved; approval never extends beyond that scope.
{mode_instruction}
{target_hint}
Relevant skills selected for this turn:
{skill_lines}

Read each selected SKILL.md completely before acting. Load references only when needed and prefer
bundled scripts for fragile or repeated procedures.

User request:
{user_prompt.strip()}
"""

    def build_command(self, mode: RunMode, session_id: str | None = None) -> list[str]:
        command = [self.config.codex_binary, "exec"]
        if session_id:
            command.extend(["resume", "--json", "--color", "never"])
            command.extend(["-c", 'approval_policy="never"'])
            command.extend(["-c", f'sandbox_mode="{self._sandbox(mode)}"'])
            if self.config.codex_network_access and self._sandbox(mode) == "workspace-write":
                command.extend(["-c", "sandbox_workspace_write.network_access=true"])
            if self.config.codex_model:
                command.extend(["--model", self.config.codex_model])
            command.extend([session_id, "-"])
            return command

        command.extend(
            [
                "--json",
                "--color",
                "never",
                "--sandbox",
                self._sandbox(mode),
                "--cd",
                str(self.config.codex_workspace.resolve()),
                "-c",
                'approval_policy="never"',
            ]
        )
        if self.config.codex_network_access and self._sandbox(mode) == "workspace-write":
            command.extend(["-c", "sandbox_workspace_write.network_access=true"])
        if self.config.codex_model:
            command.extend(["--model", self.config.codex_model])
        command.append("-")
        return command

    def _sandbox(self, mode: RunMode) -> str:
        return self.config.codex_plan_sandbox if mode is RunMode.PLAN else self.config.codex_apply_sandbox

    async def stream(
        self,
        user_prompt: str,
        *,
        mode: RunMode = RunMode.PLAN,
        session_id: str | None = None,
        target: str = "",
    ) -> AsyncIterator[dict[str, Any]]:
        selected_skills = self.select_skills(user_prompt)
        prompt = self.build_prompt(user_prompt, selected_skills, mode, target)
        command = self.build_command(mode, session_id)

        async with self._semaphore:
            process: asyncio.subprocess.Process | None = None
            stderr_task: asyncio.Task[bytes] | None = None
            try:
                async with asyncio.timeout(self.config.codex_timeout_seconds):
                    process = await asyncio.create_subprocess_exec(
                        *command,
                        cwd=self.config.codex_workspace,
                        stdin=asyncio.subprocess.PIPE,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    assert process.stdin is not None
                    assert process.stdout is not None
                    assert process.stderr is not None
                    process.stdin.write(prompt.encode())
                    await process.stdin.drain()
                    process.stdin.close()
                    stderr_task = asyncio.create_task(process.stderr.read())

                    async for raw_line in process.stdout:
                        line = raw_line.decode(errors="replace").strip()
                        if not line:
                            continue
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            logger.warning("Ignoring non-JSON Codex stdout: %s", line[:500])
                            continue
                        if not isinstance(event, dict):
                            logger.warning("Ignoring non-object Codex event: %s", line[:500])
                            continue
                        yield self._normalize_event(event, selected_skills)

                    return_code = await process.wait()
                    stderr = (await stderr_task).decode(errors="replace").strip()
                    if stderr:
                        logger.warning("Codex stderr: %s", stderr[-4000:])
                    if return_code:
                        raise CodexRuntimeError(stderr or f"Codex exited with status {return_code}")
            except TimeoutError as exc:
                raise CodexRuntimeError(f"Codex run timed out after {self.config.codex_timeout_seconds}s") from exc
            except OSError as exc:
                raise CodexRuntimeError(f"Unable to start Codex CLI: {exc}") from exc
            except asyncio.CancelledError:
                raise
            finally:
                if process and process.returncode is None:
                    process.terminate()
                    try:
                        await asyncio.wait_for(process.wait(), timeout=5)
                    except TimeoutError:
                        process.kill()
                        await process.wait()
                if stderr_task and not stderr_task.done():
                    stderr_task.cancel()

    @staticmethod
    def _normalize_event(event: dict[str, Any], skills: list[Skill]) -> dict[str, Any]:
        normalized = dict(event)
        if event.get("type") == "thread.started":
            normalized["session_id"] = event.get("thread_id")
            normalized["skills"] = [skill.name for skill in skills]
        item = event.get("item")
        if isinstance(item, dict) and item.get("type") == "agent_message":
            normalized["content"] = item.get("text", "")
        return normalized
