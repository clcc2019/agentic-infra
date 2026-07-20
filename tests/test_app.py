from collections.abc import AsyncIterator
from pathlib import Path

from fastapi.testclient import TestClient

from agentic_infra.app import create_app
from agentic_infra.config import Settings
from agentic_infra.runtime import RunMode
from agentic_infra.skills import SkillRegistry


class FakeRuntime:
    async def stream(
        self,
        user_prompt: str,
        *,
        mode: RunMode,
        session_id: str | None,
        target: str,
    ) -> AsyncIterator[dict]:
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
