from __future__ import annotations

import shutil
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SandboxMode = Literal["read-only", "workspace-write", "danger-full-access"]


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables and ``.env``."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    codex_binary: str = "codex"
    codex_model: str = ""
    codex_workspace: Path = PROJECT_ROOT
    codex_timeout_seconds: int = Field(default=900, ge=10, le=7200)
    codex_max_concurrent_runs: int = Field(default=4, ge=1, le=32)
    codex_plan_sandbox: SandboxMode = "workspace-write"
    codex_apply_sandbox: SandboxMode = "workspace-write"
    codex_network_access: bool = True

    skills_dir: Path = PROJECT_ROOT / "skills"
    skills_extra_dirs: str = ""
    max_matched_skills: int = Field(default=3, ge=1, le=10)

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    @property
    def skill_directories(self) -> list[Path]:
        directories = [self.skills_dir]
        directories.extend(
            Path(item.strip()).expanduser() for item in self.skills_extra_dirs.split(",") if item.strip()
        )
        return directories

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def codex_available(self) -> bool:
        return shutil.which(self.codex_binary) is not None


settings = Settings()
