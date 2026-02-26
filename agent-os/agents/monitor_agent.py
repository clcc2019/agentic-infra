"""Monitor Agent - Monitoring system configuration and query.

Handles VictoriaMetrics / kube-prometheus-stack metrics query, alert rule management,
ServiceMonitor configuration, and Grafana Dashboard design.
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.deepseek import DeepSeek

from agent_os.prompts import PromptBuilder
from agent_os.skills import is_skills_available
from agent_os.skills.skill_tools import get_skill_tool_functions
from agent_os.tools.mcp_registry import get_mcp_registry

DOMAIN_SKILLS = ["monitoring-ops"]
MCP_TAGS = ["monitoring", "alerting", "observability"]


def create_monitor_agent(
    db=None,
    model=None,
    enable_skills: bool = True,
) -> Agent:
    registry = get_mcp_registry()
    builder = PromptBuilder(role="monitor")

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
        agent_id="monitor-agent",
        name="MonitorAgent",
        role="Monitoring System Expert",
        model=model or DeepSeek(id="deepseek-chat"),
        tools=all_tools,
        instructions=[instructions],
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
