"""Infrastructure Deploy Agent - 基础设施部署。

负责 K8s 集群基础组件的部署和管理，包括 ArgoCD、VictoriaMetrics、
VictoriaLogs、kube-prometheus-stack 等基础设施组件的安装、升级和配置。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude

from agent_os.prompts import PromptBuilder
from agent_os.skills import is_skills_available
from agent_os.skills.skill_tools import get_skill_tool_functions
from agent_os.tools.mcp_registry import get_mcp_registry

DOMAIN_SKILLS = ["infra-deploy-guide"]
MCP_TAGS = ["deploy", "gitops", "argocd", "helm", "kubectl", "kubernetes", "manifest"]


def create_infra_deploy_agent(
    db=None,
    model=None,
    enable_skills: bool = True,
) -> Agent:
    registry = get_mcp_registry()
    builder = PromptBuilder(role="deploy")

    mcp_tools = registry.get_mcp_tools_by_tags(MCP_TAGS)
    if not mcp_tools:
        mcp_tools = registry.get_all_mcp_tools()
    all_tools: list = list(mcp_tools)

    if enable_skills and is_skills_available():
        builder.with_skills(DOMAIN_SKILLS)
        all_tools.extend(get_skill_tool_functions())

    mcp_summary = registry.get_summary()
    if mcp_summary:
        builder.add_instructions(mcp_summary)

    instructions = builder.build()

    return Agent(
        agent_id="infra-deploy-agent",
        name="InfraDeployAgent",
        role="基础设施部署工程师",
        model=model or Claude(id="claude-sonnet-4-5"),
        tools=all_tools,
        instructions=[instructions],
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
