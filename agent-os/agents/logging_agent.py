"""Logging Agent - 日志系统管理与分析。

负责 VictoriaLogs 日志查询、日志采集配置管理、
日志告警规则和日志保留策略管理。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from agno.tools.mcp import MCPTools

LOGGING_INSTRUCTIONS = [
    "你是一个专业的日志系统运维专家。",
    "你的职责包括：",
    "1. 使用 LogsQL 查询 VictoriaLogs 中的应用日志",
    "2. 分析日志模式，识别错误趋势和异常",
    "3. 管理日志采集配置（Vector/Fluent-bit）",
    "4. 配置日志告警规则",
    "5. 管理日志保留策略和存储优化",
    "",
    "日志查询技巧：",
    "- 使用 _stream 过滤器缩小范围：{namespace=X, pod=Y}",
    "- 使用关键词过滤：error, exception, panic, fatal",
    "- 对长时间范围自动分段查询，避免超时",
    "- 结合上下文日志（前后各 5-10 行）辅助分析",
    "",
    "始终以结构化方式呈现日志分析结果。",
]


def create_logging_agent(
    aianalysis_mcp: MCPTools,
    db=None,
    model=None,
) -> Agent:
    return Agent(
        agent_id="logging-agent",
        name="LoggingAgent",
        role="日志系统专家",
        model=model or DeepSeek(id="deepseek-chat"),
        tools=[aianalysis_mcp],
        instructions=LOGGING_INSTRUCTIONS,
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
