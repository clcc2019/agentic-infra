"""Operations Team - 运维团队。

Route 模式：根据用户问题自动路由到最合适的 Agent。
用于日常运维交互，Leader 判断问题类型并分发给专业 Agent。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.team import Team
from agno.team.mode import TeamMode


def create_ops_team(
    monitor_agent: Agent,
    logging_agent: Agent,
    maintenance_agent: Agent,
    db=None,
    model=None,
) -> Team:
    return Team(
        team_id="ops-team",
        name="运维团队",
        model=model or Claude(id="claude-sonnet-4-5"),
        mode=TeamMode.route,
        members=[monitor_agent, logging_agent, maintenance_agent],
        instructions=[
            "你是运维团队的调度员，负责将用户请求路由到合适的专家。",
            "",
            "路由规则：",
            "- 监控指标查询、告警规则、Dashboard → MonitorAgent",
            "- 日志查询、日志分析、日志配置 → LoggingAgent",
            "- Pod/节点故障诊断、集群健康检查、链路追踪 → MaintenanceAgent",
            "",
            "如果问题跨越多个领域，路由到 MaintenanceAgent 进行综合诊断。",
        ],
        db=db,
        add_datetime_to_context=True,
        markdown=True,
    )
