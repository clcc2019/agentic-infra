"""AgentOS 应用入口 — 可插拔的 MCP + Skills 架构。

MCP Servers 和 Skills 均通过配置文件声明，启动时自动发现：
- MCP: 读取 mcp_servers.yaml → MCPRegistry 自动连接
- Skills: 扫描 agent-os/skills/ + ~/.cursor/skills/ + 自定义目录

启动命令:
    fastapi dev agent-os/app.py          # 开发模式
    fastapi run agent-os/app.py --port 8000  # 生产模式
"""

from __future__ import annotations

import logging
from pathlib import Path

from agno.db.postgres import PostgresDb
from agno.db.sqlite import SqliteDb
from agno.models.anthropic import Claude
from agno.models.deepseek import DeepSeek
from agno.os import AgentOS

from agent_os.agents.infra_deploy import create_infra_deploy_agent
from agent_os.agents.logging_agent import create_logging_agent
from agent_os.agents.maintenance_agent import create_maintenance_agent
from agent_os.agents.middleware_agent import create_middleware_agent
from agent_os.agents.monitor_agent import create_monitor_agent
from agent_os.config import settings
from agent_os.skills.registry import get_registry as get_skill_registry
from agent_os.skills.skill_tools import bind_registry
from agent_os.teams.infra_team import create_infra_team
from agent_os.teams.ops_team import create_ops_team
from agent_os.tools.mcp_registry import MCPRegistry, MCPServerConfig, get_mcp_registry
from agent_os.workflows.cluster_bootstrap import create_cluster_bootstrap_workflow
from agent_os.workflows.component_deploy import create_component_deploy_workflow

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 1. Skills — 可插拔初始化
# ---------------------------------------------------------------------------
_project_root = Path(__file__).parent.parent
_builtin_skills_dir = Path(__file__).parent / "skills"
_cursor_skills_dir = Path.home() / ".cursor" / "skills"

_skills_dirs: list[Path | str] = [_builtin_skills_dir]
if _cursor_skills_dir.exists():
    _skills_dirs.append(_cursor_skills_dir)
for extra in settings.extra_skills_dirs:
    if extra:
        _skills_dirs.append(extra)

skill_registry = get_skill_registry(_skills_dirs)
bind_registry(skill_registry)

logger.info(
    "Skills initialized: %d skills from %d dirs — %s",
    len(skill_registry.get_all_skills()),
    len(_skills_dirs),
    skill_registry.get_skill_names(),
)

# ---------------------------------------------------------------------------
# 2. MCP — 可插拔初始化（从 YAML 配置文件加载）
# ---------------------------------------------------------------------------
mcp_registry = get_mcp_registry()

_mcp_config_raw = settings.mcp_config_path
_mcp_config_path = Path(_mcp_config_raw) if Path(_mcp_config_raw).is_absolute() else _project_root / _mcp_config_raw
if _mcp_config_path.exists():
    mcp_registry.load_from_yaml(_mcp_config_path)
else:
    logger.info("No mcp_servers.yaml found, using env-based MCP config")
    mcp_registry.load_from_env([
        {
            "name": "aianalysis",
            "url": settings.aianalysis_mcp_url,
            "description": "可观测性分析",
            "tags": ["monitoring", "logging", "alerting", "tracing", "observability"],
            "trigger_keywords": ["指标", "告警", "日志", "Pod", "节点", "集群"],
        },
        {
            "name": "argocd",
            "url": settings.argocd_mcp_url,
            "description": "ArgoCD GitOps 管理",
            "tags": ["deploy", "gitops", "argocd"],
            "trigger_keywords": ["ArgoCD", "GitOps", "同步", "回滚"],
        },
        {
            "name": "deploy",
            "url": settings.deploy_mcp_url,
            "description": "Kubernetes 部署操作",
            "tags": ["deploy", "helm", "kubectl", "kubernetes"],
            "trigger_keywords": ["Helm", "部署", "kubectl", "namespace"],
        },
        {
            "name": "gitops",
            "url": settings.gitops_mcp_url,
            "description": "GitOps 仓库操作",
            "tags": ["gitops", "git", "manifest"],
            "trigger_keywords": ["Git", "仓库", "提交", "推送", "values"],
        },
    ])

# ---------------------------------------------------------------------------
# 3. Database
# ---------------------------------------------------------------------------
if settings.is_postgres:
    db = PostgresDb(db_url=settings.database_url)
else:
    db_path = settings.database_url.replace("sqlite:///", "")
    db = SqliteDb(db_file=db_path)

# ---------------------------------------------------------------------------
# 4. Models
# ---------------------------------------------------------------------------
claude_model = Claude(id="claude-sonnet-4-5")
deepseek_model = DeepSeek(id="deepseek-chat")

# ---------------------------------------------------------------------------
# 5. Agents — MCP 工具从 Registry 自动发现
# ---------------------------------------------------------------------------
_enable_skills = settings.enable_skills

monitor_agent = create_monitor_agent(db=db, model=deepseek_model, enable_skills=_enable_skills)
maintenance_agent = create_maintenance_agent(db=db, model=claude_model, enable_skills=_enable_skills)
logging_agent = create_logging_agent(db=db, model=deepseek_model, enable_skills=_enable_skills)
infra_deploy_agent = create_infra_deploy_agent(db=db, model=claude_model, enable_skills=_enable_skills)
middleware_agent = create_middleware_agent(db=db, model=claude_model, enable_skills=_enable_skills)

# ---------------------------------------------------------------------------
# 6. Teams
# ---------------------------------------------------------------------------
ops_team = create_ops_team(monitor_agent, logging_agent, maintenance_agent, db=db)
infra_team = create_infra_team(infra_deploy_agent, middleware_agent, monitor_agent, db=db)

# ---------------------------------------------------------------------------
# 7. Workflows
# ---------------------------------------------------------------------------
cluster_bootstrap = create_cluster_bootstrap_workflow(
    infra_deploy_agent, monitor_agent, logging_agent, maintenance_agent,
)
component_deploy = create_component_deploy_workflow(infra_deploy_agent, maintenance_agent)

# ---------------------------------------------------------------------------
# 8. AgentOS
# ---------------------------------------------------------------------------
agent_os = AgentOS(
    agents=[monitor_agent, maintenance_agent, logging_agent, infra_deploy_agent, middleware_agent],
    teams=[ops_team, infra_team],
    workflows=[cluster_bootstrap, component_deploy],
    db=db,
)

app = agent_os.get_app()


# ---------------------------------------------------------------------------
# 9. Lifespan — MCP 自动连接/断开 + 管理 API
# ---------------------------------------------------------------------------
@app.on_event("startup")
async def _startup():
    results = await mcp_registry.connect_all()
    connected = sum(1 for v in results.values() if v)
    total = len(results)
    logger.info("MCP startup: %d/%d servers connected", connected, total)
    for name, ok in results.items():
        if not ok:
            logger.warning("  ❌ %s — unavailable (will retry on demand)", name)


@app.on_event("shutdown")
async def _shutdown():
    await mcp_registry.disconnect_all()
    logger.info("MCP shutdown: all connections closed")


# ---------------------------------------------------------------------------
# 10. 管理 API — 运行时热插拔 MCP 和 Skills
# ---------------------------------------------------------------------------
from fastapi import HTTPException
from pydantic import BaseModel


class MCPServerRequest(BaseModel):
    name: str
    url: str
    description: str = ""
    tags: list[str] = []
    trigger_keywords: list[str] = []


class SkillDirRequest(BaseModel):
    directory: str


@app.get("/api/admin/mcp/status")
async def mcp_status():
    """查看所有 MCP Server 状态。"""
    return {"servers": mcp_registry.get_server_status()}


@app.post("/api/admin/mcp/register")
async def mcp_register(req: MCPServerRequest):
    """运行时注册新的 MCP Server。"""
    cfg = MCPServerConfig(
        name=req.name,
        url=req.url,
        description=req.description,
        tags=req.tags,
        trigger_keywords=req.trigger_keywords,
    )
    mcp_registry.register(cfg)
    ok = await mcp_registry.reconnect(req.name)
    return {"registered": True, "connected": ok}


@app.delete("/api/admin/mcp/{name}")
async def mcp_unregister(name: str):
    """运行时注销 MCP Server。"""
    await mcp_registry.unregister(name)
    return {"unregistered": True}


@app.post("/api/admin/mcp/{name}/reconnect")
async def mcp_reconnect(name: str):
    """重连指定 MCP Server。"""
    ok = await mcp_registry.reconnect(name)
    return {"reconnected": ok}


@app.post("/api/admin/mcp/health")
async def mcp_health():
    """MCP 健康检查。"""
    results = await mcp_registry.health_check()
    return {"health": results}


@app.get("/api/admin/skills/status")
async def skills_status():
    """查看所有 Skills 状态。"""
    return skill_registry.get_status()


@app.post("/api/admin/skills/add-directory")
async def skills_add_dir(req: SkillDirRequest):
    """运行时添加新的 Skills 目录。"""
    count = skill_registry.add_directory(req.directory)
    return {"added": True, "new_skills": count, "total": len(skill_registry.get_all_skills())}


@app.delete("/api/admin/skills/remove-directory")
async def skills_remove_dir(req: SkillDirRequest):
    """运行时移除 Skills 目录。"""
    removed = skill_registry.remove_directory(req.directory)
    return {"removed": removed, "total": len(skill_registry.get_all_skills())}


@app.post("/api/admin/skills/reload")
async def skills_reload():
    """重新扫描所有 Skills 目录。"""
    total = skill_registry.reload()
    return {"reloaded": True, "total": total}
