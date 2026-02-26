"""AgentOS 应用入口。

启动命令:
    fastapi dev agent-os/app.py          # 开发模式
    fastapi run agent-os/app.py --port 8000  # 生产模式
"""

from __future__ import annotations

import asyncio
import logging

from agno.db.postgres import PostgresDb
from agno.db.sqlite import SqliteDb
from agno.models.anthropic import Claude
from agno.models.deepseek import DeepSeek
from agno.os import AgentOS
from agno.tools.mcp import MCPTools

from agent_os.agents.infra_deploy import create_infra_deploy_agent
from agent_os.agents.logging_agent import create_logging_agent
from agent_os.agents.maintenance_agent import create_maintenance_agent
from agent_os.agents.middleware_agent import create_middleware_agent
from agent_os.agents.monitor_agent import create_monitor_agent
from agent_os.config import settings
from agent_os.teams.infra_team import create_infra_team
from agent_os.teams.ops_team import create_ops_team
from agent_os.workflows.cluster_bootstrap import create_cluster_bootstrap_workflow
from agent_os.workflows.component_deploy import create_component_deploy_workflow

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
if settings.is_postgres:
    db = PostgresDb(db_url=settings.database_url)
else:
    db_path = settings.database_url.replace("sqlite:///", "")
    db = SqliteDb(db_file=db_path)

# ---------------------------------------------------------------------------
# MCP connections (lazy – connected on first request via lifespan)
# ---------------------------------------------------------------------------
aianalysis_mcp = MCPTools(
    url=settings.aianalysis_mcp_url,
    tool_name_prefix="aianalysis",
)
argocd_mcp = MCPTools(
    url=settings.argocd_mcp_url,
    tool_name_prefix="argocd",
)
deploy_mcp = MCPTools(
    url=settings.deploy_mcp_url,
    tool_name_prefix="deploy",
)
gitops_mcp = MCPTools(
    url=settings.gitops_mcp_url,
    tool_name_prefix="gitops",
)

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
claude_model = Claude(id="claude-sonnet-4-5")
deepseek_model = DeepSeek(id="deepseek-chat")

# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------
monitor_agent = create_monitor_agent(aianalysis_mcp, db=db, model=deepseek_model)
maintenance_agent = create_maintenance_agent(aianalysis_mcp, db=db, model=claude_model)
logging_agent = create_logging_agent(aianalysis_mcp, db=db, model=deepseek_model)
infra_deploy_agent = create_infra_deploy_agent(argocd_mcp, deploy_mcp, gitops_mcp, db=db, model=claude_model)
middleware_agent = create_middleware_agent(argocd_mcp, deploy_mcp, gitops_mcp, db=db, model=claude_model)

# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------
ops_team = create_ops_team(monitor_agent, logging_agent, maintenance_agent, db=db)
infra_team = create_infra_team(infra_deploy_agent, middleware_agent, monitor_agent, db=db)

# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------
cluster_bootstrap = create_cluster_bootstrap_workflow(
    infra_deploy_agent, monitor_agent, logging_agent, maintenance_agent
)
component_deploy = create_component_deploy_workflow(infra_deploy_agent, maintenance_agent)

# ---------------------------------------------------------------------------
# AgentOS
# ---------------------------------------------------------------------------
agent_os = AgentOS(
    agents=[monitor_agent, maintenance_agent, logging_agent, infra_deploy_agent, middleware_agent],
    teams=[ops_team, infra_team],
    workflows=[cluster_bootstrap, component_deploy],
    db=db,
)

app = agent_os.get_app()


# ---------------------------------------------------------------------------
# Lifespan: connect / disconnect MCP servers
# ---------------------------------------------------------------------------
_original_startup = getattr(app, "on_startup", [])


@app.on_event("startup")
async def _connect_mcp_servers():
    for mcp in (aianalysis_mcp, argocd_mcp, deploy_mcp, gitops_mcp):
        try:
            await mcp.connect()
            logger.info("Connected to MCP: %s", mcp.url)
        except Exception:
            logger.warning("MCP not available: %s (will retry on demand)", mcp.url)


@app.on_event("shutdown")
async def _disconnect_mcp_servers():
    for mcp in (aianalysis_mcp, argocd_mcp, deploy_mcp, gitops_mcp):
        try:
            await mcp.close()
        except Exception:
            pass
