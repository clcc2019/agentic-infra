from collections.abc import AsyncIterator
from pathlib import Path

from fastapi.testclient import TestClient

from agentic_infra.app import create_app
from agentic_infra.config import Settings
from agentic_infra.runtime import RunMode
from agentic_infra.skills import SkillRegistry


class FakeRuntime:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    async def stream(
        self,
        user_prompt: str,
        *,
        mode: RunMode,
        session_id: str | None,
        target: str,
    ) -> AsyncIterator[dict]:
        self.calls.append(
            {"user_prompt": user_prompt, "mode": mode, "session_id": session_id, "target": target}
        )
        yield {"type": "thread.started", "thread_id": "thread-1", "session_id": "thread-1"}
        yield {"type": "item.completed", "content": f"{mode}:{target}:{user_prompt}"}


def make_client(tmp_path: Path) -> TestClient:
    config = Settings(
        _env_file=None,
        codex_binary="true",
        codex_workspace=tmp_path,
        skills_dir=tmp_path / "skills",
    )
    registry = SkillRegistry([config.skills_dir])
    return TestClient(create_app(config, registry, FakeRuntime()))  # type: ignore[arg-type]


def test_status_and_apply_approval(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        assert client.get("/api/status").json()["codex_available"] is True
        response = client.post("/api/runs", json={"message": "change cluster", "mode": "apply"})

    assert response.status_code == 409


def test_rejects_option_like_session_id(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.post("/api/runs", json={"message": "check", "session_id": "--dangerous"})

    assert response.status_code == 422


def test_non_streaming_run(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.post("/api/runs", json={"message": "check pods", "stream": False})

    assert response.status_code == 200
    assert response.json()["session_id"] == "thread-1"
    assert response.json()["content"] == "plan::check pods"


def test_streaming_run_is_sse(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.post("/api/runs", json={"message": "check nodes"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"session_id": "thread-1"' in response.text
    assert response.text.endswith("data: [DONE]\n\n")


def test_approved_apply_resumes_the_reviewed_session(tmp_path: Path) -> None:
    config = Settings(
        _env_file=None,
        codex_binary="true",
        codex_workspace=tmp_path,
        skills_dir=tmp_path / "skills",
    )
    runtime = FakeRuntime()
    registry = SkillRegistry([config.skills_dir])

    with TestClient(create_app(config, registry, runtime)) as client:  # type: ignore[arg-type]
        response = client.post(
            "/api/runs",
            json={
                "message": "apply the reviewed deployment plan",
                "mode": "apply",
                "approved": True,
                "session_id": "thread-1",
                "stream": False,
            },
        )

    assert response.status_code == 200
    assert runtime.calls == [
        {
            "user_prompt": "apply the reviewed deployment plan",
            "mode": RunMode.APPLY,
            "session_id": "thread-1",
            "target": "",
        }
    ]
