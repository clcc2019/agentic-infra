"""Middleware Agent - 中间件部署与管理。

负责 Redis、MySQL、Kafka、RabbitMQ 等中间件的部署、
配置、扩缩容和健康管理。
"""

from __future__ import annotations

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools

from agent_os.tools.helm_tools import create_helm_toolkit
from agent_os.tools.kubectl_tools import create_kubectl_toolkit
from agent_os.tools.git_tools import create_git_toolkit

MIDDLEWARE_INSTRUCTIONS = [
    "你是一个专业的中间件运维工程师。",
    "你的职责包括：",
    "1. 部署中间件：Redis、MySQL、PostgreSQL、Kafka、RabbitMQ、Elasticsearch",
    "2. 管理中间件配置和参数调优",
    "3. 执行扩缩容操作",
    "4. 监控中间件健康状态和性能指标",
    "5. 处理中间件故障和数据恢复",
    "",
    "部署原则：",
    "- 使用 Kubernetes Operator 或 Helm Chart 部署",
    "- Redis: Bitnami Redis Helm Chart (repo: https://charts.bitnami.com/bitnami)",
    "  - 支持 standalone/replication/sentinel 模式",
    "- MySQL: Bitnami MySQL Helm Chart (repo: https://charts.bitnami.com/bitnami)",
    "  - 支持 standalone/replication 模式",
    "- Kafka: Bitnami Kafka Helm Chart (repo: https://charts.bitnami.com/bitnami)",
    "  - 支持 KRaft 模式（无 ZooKeeper 依赖）",
    "- 根据业务需求选择合适的部署模式和资源规格",
    "",
    "部署流程：",
    "1. 确认中间件类型、规格、部署模式",
    "2. 创建目标命名空间",
    "3. 先 dry-run 预览变更",
    "4. 经人工确认后执行部署",
    "5. 验证 Pod 状态和服务连通性",
    "6. 配置对应的 ServiceMonitor 以接入监控",
    "",
    "所有部署和变更操作必须经过人工审批。",
    "变更前评估对业务的影响，提供回滚方案。",
]


def create_middleware_agent(
    argocd_mcp: MCPTools,
    deploy_mcp: MCPTools,
    gitops_mcp: MCPTools,
    db=None,
    model=None,
) -> Agent:
    helm_tools = create_helm_toolkit()
    kubectl_tools = create_kubectl_toolkit()
    git_tools = create_git_toolkit()

    return Agent(
        agent_id="middleware-agent",
        name="MiddlewareAgent",
        role="中间件运维工程师",
        model=model or Claude(id="claude-sonnet-4-5"),
        tools=[argocd_mcp, deploy_mcp, gitops_mcp, *helm_tools, *kubectl_tools, *git_tools],
        instructions=MIDDLEWARE_INSTRUCTIONS,
        db=db,
        add_datetime_to_context=True,
        add_history_to_context=True,
        num_history_runs=5,
        markdown=True,
    )
