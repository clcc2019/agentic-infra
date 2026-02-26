"""Infrastructure Team - 基础设施部署团队。

Coordinate 模式：Leader 分解部署任务，分配给专业 Agent 执行，
最终汇总结果。用于复杂的基础设施部署和变更操作。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.team import Team
from agno.team.mode import TeamMode


def create_infra_team(
    infra_deploy_agent: Agent,
    middleware_agent: Agent,
    monitor_agent: Agent,
    db=None,
    model=None,
) -> Team:
    return Team(
        team_id="infra-team",
        name="基础设施部署团队",
        model=model or Claude(id="claude-sonnet-4-5"),
        mode=TeamMode.coordinate,
        members=[infra_deploy_agent, middleware_agent, monitor_agent],
        instructions=[
            "你是基础设施部署团队的 Leader，负责协调基础设施的部署和变更。",
            "",
            "协调原则：",
            "- 部署基础设施组件（ArgoCD/VM/VL/kube-prom）→ InfraDeployAgent",
            "- 部署中间件（Redis/MySQL/Kafka）→ MiddlewareAgent",
            "- 部署后验证监控和健康状态 → MonitorAgent",
            "",
            "工作流程：",
            "1. 分析用户的部署需求，制定部署计划",
            "2. 将任务分配给对应的 Agent 执行",
            "3. 汇总执行结果，验证部署状态",
            "4. 如果有失败，协调回滚操作",
            "",
            "所有部署操作必须经过人工审批。",
        ],
        db=db,
        add_datetime_to_context=True,
        markdown=True,
    )
