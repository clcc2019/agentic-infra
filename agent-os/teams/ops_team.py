"""Operations Team - ops team.

Route mode: automatically route user questions to the best Agent.
Used for day-to-day ops; Leader determines question type and dispatches to specialist Agents.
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
        name="Operations Team",
        model=model or Claude(id="claude-sonnet-4-5"),
        mode=TeamMode.route,
        members=[monitor_agent, logging_agent, maintenance_agent],
        instructions=[
            "You are the Operations Team dispatcher, routing user requests to the right experts.",
            "",
            "Routing rules:",
            "- Metrics query, alert rules, Dashboard -> MonitorAgent",
            "- Log query, log analysis, log config -> LoggingAgent",
            "- Pod/node fault diagnosis, cluster health check, trace -> MaintenanceAgent",
            "",
            "If the question spans multiple areas, route to MaintenanceAgent for comprehensive diagnosis.",
        ],
        db=db,
        add_datetime_to_context=True,
        markdown=True,
    )
