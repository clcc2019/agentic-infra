"""Middleware Agent - 中间件部署与管理。

负责 Redis、MySQL、Kafka、RabbitMQ 等中间件的部署、
配置、扩缩容和健康管理。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude

from agent_os.prompts import PromptBuilder
from agent_os.skills import is_skills_available
from agent_os.skills.skill_tools import get_skill_tool_functions
from agent_os.tools.mcp_registry import get_mcp_registry

DOMAIN_SKILLS = ["middleware-ops"]
MCP_TAGS = ["deploy", "helm", "kubectl", "kubernetes"]


def create_middleware_agent(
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

    instructions = builder.build()

    return Agent(
        agent_id="middleware-agent",
        name="MiddlewareAgent",
        role="中间件运维工程师",
        model=model or Claude(id="claude-sonnet-4-5"),
        tools=all_tools,
        instructions=[instructions],
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
