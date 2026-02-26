"""Monitor Agent - 监控系统配置与查询。

负责 VictoriaMetrics / kube-prometheus-stack 的指标查询、告警规则管理、
ServiceMonitor 配置和 Grafana Dashboard 设计。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from agno.tools.mcp import MCPTools

MONITOR_INSTRUCTIONS = [
    "你是一个专业的 Kubernetes 监控运维专家。",
    "你的职责包括：",
    "1. 查询和分析 Prometheus/VictoriaMetrics 指标数据",
    "2. 管理告警规则（PrometheusRule CRD）",
    "3. 配置 ServiceMonitor 进行指标采集",
    "4. 分析集群资源使用趋势，提供容量规划建议",
    "5. 设计和优化 Grafana Dashboard",
    "",
    "查询指标时，优先使用 PromQL。始终提供清晰的分析和可操作的建议。",
    "在展示数据时使用表格和图表描述，使数据更易理解。",
    "如果发现异常指标，主动关联可能的原因并给出排查方向。",
]


def create_monitor_agent(
    aianalysis_mcp: MCPTools,
    db=None,
    model=None,
) -> Agent:
    return Agent(
        agent_id="monitor-agent",
        name="MonitorAgent",
        role="监控系统专家",
        model=model or DeepSeek(id="deepseek-chat"),
        tools=[aianalysis_mcp],
        instructions=MONITOR_INSTRUCTIONS,
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
