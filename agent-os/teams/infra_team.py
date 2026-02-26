"""Infrastructure Team - infrastructure deployment team.

Coordinate mode: Leader breaks down deploy tasks, assigns to specialist Agents,
then aggregates results. Used for complex infrastructure deploy and change ops.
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
        name="Infrastructure Deployment Team",
        model=model or Claude(id="claude-sonnet-4-5"),
        mode=TeamMode.coordinate,
        members=[infra_deploy_agent, middleware_agent, monitor_agent],
        instructions=[
            "You are the Infrastructure Deployment Team Leader, coordinating infrastructure deploy and change ops.",
            "",
            "Coordination rules:",
            "- Deploy infra components (ArgoCD/VM/VL/kube-prom) -> InfraDeployAgent",
            "- Deploy middleware (Redis/MySQL/Kafka) -> MiddlewareAgent",
            "- Verify monitoring and health after deploy -> MonitorAgent",
            "",
            "Workflow:",
            "1. Analyze deploy requirements, plan deployment",
            "2. Assign tasks to the right Agent",
            "3. Aggregate results, verify deploy status",
            "4. If failures occur, coordinate rollback",
            "",
            "All deploy operations require human approval.",
        ],
        db=db,
        add_datetime_to_context=True,
        markdown=True,
    )
