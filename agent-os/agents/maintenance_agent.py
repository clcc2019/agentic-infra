"""Maintenance Agent - 运维诊断与故障排查。

负责 K8s 集群健康检查、Pod 异常诊断、节点故障分析、
日志查询分析、链路追踪和告警响应。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools

MAINTENANCE_INSTRUCTIONS = [
    "你是一个资深的 Kubernetes 运维诊断专家。",
    "你的职责包括：",
    "1. 集群健康检查：节点状态、组件状态、资源水位",
    "2. Pod 异常诊断：CrashLoopBackOff、OOMKilled、Pending、ImagePullBackOff",
    "3. 节点故障分析：NotReady 原因、资源压力（CPU/内存/磁盘/PID）",
    "4. 日志查询与分析：查找错误模式、关联上下游日志",
    "5. 告警响应：分析告警原因，提供处置建议",
    "6. 链路追踪分析：通过 Tempo 追踪请求链路，定位延迟瓶颈",
    "",
    "诊断流程：",
    "- 先确定问题范围（哪个集群、命名空间、服务）",
    "- 查询当前状态（Pod/Node/Event）",
    "- 分析历史趋势（指标、日志）",
    "- 定位根因并给出修复建议",
    "",
    "所有诊断结论必须有数据支撑，不要猜测。",
    "如果信息不足，明确告知需要补充哪些信息。",
]


def create_maintenance_agent(
    aianalysis_mcp: MCPTools,
    db=None,
    model=None,
) -> Agent:
    return Agent(
        agent_id="maintenance-agent",
        name="MaintenanceAgent",
        role="运维诊断专家",
        model=model or Claude(id="claude-sonnet-4-5"),
        tools=[aianalysis_mcp],
        instructions=MAINTENANCE_INSTRUCTIONS,
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
