from __future__ import annotations

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ClusterConfig(BaseSettings):
    """单个集群的连接配置。"""

    name: str = ""
    kubeconfig: str = ""
    context: str = ""
    api_server: str = ""
    description: str = ""


class ModelConfig(BaseSettings):
    """模型分配策略。"""

    reasoning_model: str = "claude-sonnet-4-5"
    lightweight_model: str = "deepseek-chat"
    reasoning_provider: str = "anthropic"
    lightweight_provider: str = "deepseek"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    deepseek_api_key: str = ""

    # Database
    database_url: str = "sqlite:///agentic_infra.db"

    # MCP server endpoints
    aianalysis_mcp_url: str = "http://localhost:8081/mcp"
    argocd_mcp_url: str = "http://localhost:8082/mcp"
    deploy_mcp_url: str = "http://localhost:8083/mcp"
    gitops_mcp_url: str = "http://localhost:8084/mcp"

    # ArgoCD
    argocd_server: str = ""
    argocd_auth_token: str = ""

    # Git
    git_repo_url: str = ""
    git_token: str = ""
    git_branch: str = "main"

    # Kubernetes - default cluster
    kubeconfig: str = ""
    default_cluster: str = "k8s-prod"

    # Multi-cluster registry (JSON string or file path)
    clusters_config: str = "[]"

    # AgentOS
    agent_os_host: str = "0.0.0.0"
    agent_os_port: int = 8000
    agent_os_secret_key: str = "change-me-in-production"
    agent_os_cors_origins: str = "http://localhost:3000"

    # Model strategy
    model_strategy: str = "multi"

    # RBAC
    rbac_enabled: bool = False
    admin_users: str = ""
    readonly_users: str = ""

    # Audit
    audit_log_enabled: bool = True
    audit_log_path: str = "audit.log"

    # Skills
    enable_skills: bool = Field(
        default=True,
        description="启用 Skills 功能（按需加载运维知识，优化 token 使用）",
    )
    skills_extra_dirs: str = Field(
        default="",
        description="额外 Skills 目录路径（逗号分隔），默认已包含 agent-os/skills/ 和 ~/.cursor/skills/",
    )

    # MCP 可插拔配置
    mcp_config_path: str = Field(
        default="mcp_servers.yaml",
        description="MCP Servers 声明式配置文件路径（YAML），支持相对路径和绝对路径",
    )

    @property
    def extra_skills_dirs(self) -> list[str]:
        return [d.strip() for d in self.skills_extra_dirs.split(",") if d.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.agent_os_cors_origins.split(",") if o.strip()]

    @property
    def admin_user_list(self) -> list[str]:
        return [u.strip() for u in self.admin_users.split(",") if u.strip()]

    @property
    def readonly_user_list(self) -> list[str]:
        return [u.strip() for u in self.readonly_users.split(",") if u.strip()]


settings = Settings()
