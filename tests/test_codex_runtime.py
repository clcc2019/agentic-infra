from pathlib import Path

from agentic_infra.config import Settings
from agentic_infra.runtime import CodexRuntime, RunMode
from agentic_infra.skills import SkillRegistry


def runtime(tmp_path: Path) -> CodexRuntime:
    config = Settings(
        _env_file=None,
        codex_workspace=tmp_path,
        skills_dir=tmp_path / "skills",
        codex_network_access=True,
    )
    return CodexRuntime(config, SkillRegistry([config.skills_dir]))


def test_new_run_command_is_json_and_network_enabled(tmp_path: Path) -> None:
    command = runtime(tmp_path).build_command(RunMode.PLAN)

    assert command[:2] == ["codex", "exec"]
    assert "--json" in command
    assert "workspace-write" in command
    assert "sandbox_workspace_write.network_access=true" in command
    assert command[-1] == "-"


def test_resume_command_uses_thread_id(tmp_path: Path) -> None:
    command = runtime(tmp_path).build_command(RunMode.APPLY, "019f-thread")

    assert command[:3] == ["codex", "exec", "resume"]
    assert command[-2:] == ["019f-thread", "-"]


def test_prompt_distinguishes_plan_and_apply(tmp_path: Path) -> None:
    codex = runtime(tmp_path)

    plan = codex.build_prompt("check pods", [], RunMode.PLAN)
    apply = codex.build_prompt("upgrade release", [], RunMode.APPLY)

    assert "This is PLAN mode" in plan
    assert "do not change" in plan
    assert "This is APPLY mode" in apply
    assert "exact user request" in apply


def test_normalizes_codex_agent_message() -> None:
    event = {"type": "item.completed", "item": {"type": "agent_message", "text": "done"}}

    assert CodexRuntime._normalize_event(event, [])["content"] == "done"
