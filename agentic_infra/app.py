from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agentic_infra.config import Settings, settings
from agentic_infra.runtime import CodexRuntime, RunMode
from agentic_infra.runtime.codex import CodexRuntimeError
from agentic_infra.skills import SkillRegistry


class RunRequest(BaseModel):
    message: str = Field(min_length=1, max_length=100_000)
    session_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
    stream: bool = True
    mode: RunMode = RunMode.PLAN
    approved: bool = False


TargetPath = Annotated[str, Path(min_length=1, max_length=128)]


def create_app(
    config: Settings | None = None,
    registry: SkillRegistry | None = None,
    runtime: CodexRuntime | None = None,
) -> FastAPI:
    app_settings = config or settings
    skill_registry = registry or SkillRegistry(app_settings.skill_directories)
    codex_runtime = runtime or CodexRuntime(app_settings, skill_registry)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        skill_registry.reload()
        yield

    app = FastAPI(
        title="Agentic Infra",
        version="0.2.0",
        description="Codex + CLI + Skills infrastructure operations runtime",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def runtime_status() -> dict[str, object]:
        return {
            "status": "ok" if app_settings.codex_available else "degraded",
            "codex_available": app_settings.codex_available,
            "skills": len(skill_registry.all()),
        }

    @app.get("/health")
    async def health() -> dict[str, object]:
        return runtime_status()

    @app.get("/api/status")
    async def api_status() -> dict[str, object]:
        return runtime_status()

    @app.get("/config")
    async def config_status() -> dict[str, object]:
        return {
            "runtime": "codex-cli",
            "workspace": str(app_settings.codex_workspace),
            "model": app_settings.codex_model or "codex default",
            "skills": len(skill_registry.all()),
        }

    @app.get("/api/skills/status")
    async def skills_status() -> dict[str, object]:
        return skill_registry.status()

    @app.post("/api/skills/reload")
    async def skills_reload() -> dict[str, object]:
        return {"reloaded": True, "total": skill_registry.reload()}

    async def execute(request: RunRequest, target: str = ""):
        if request.mode is RunMode.APPLY and not request.approved:
            raise HTTPException(status_code=409, detail="Apply mode requires explicit approved=true")
        if not app_settings.codex_available:
            raise HTTPException(status_code=503, detail=f"Codex CLI not found: {app_settings.codex_binary}")

        events = codex_runtime.stream(
            request.message,
            mode=request.mode,
            session_id=request.session_id,
            target=target,
        )
        if request.stream:
            return StreamingResponse(_as_sse(events), media_type="text/event-stream")

        collected: list[dict] = []
        try:
            async for event in events:
                collected.append(event)
        except CodexRuntimeError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {
            "session_id": next(
                (event.get("session_id") for event in collected if event.get("session_id")),
                request.session_id,
            ),
            "content": "".join(str(event.get("content", "")) for event in collected),
            "events": collected,
        }

    @app.post("/api/runs")
    async def run(request: RunRequest):
        return await execute(request)

    @app.post("/agents/{target}/runs", include_in_schema=False)
    async def legacy_agent_run(target: TargetPath, request: RunRequest):
        return await execute(request, f"legacy agent/{target}")

    @app.post("/teams/{target}/runs", include_in_schema=False)
    async def legacy_team_run(target: TargetPath, request: RunRequest):
        return await execute(request, f"legacy team/{target}")

    @app.post("/workflows/{target}/runs", include_in_schema=False)
    async def legacy_workflow_run(target: TargetPath, request: RunRequest):
        return await execute(request, f"workflow/{target}")

    return app


async def _as_sse(events: AsyncIterator[dict]) -> AsyncIterator[str]:
    try:
        async for event in events:
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
    except CodexRuntimeError as exc:
        yield f"data: {json.dumps({'type': 'error', 'content': f'[Codex error] {exc}'}, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


app = create_app()
