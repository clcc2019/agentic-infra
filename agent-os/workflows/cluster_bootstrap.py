"""集群初始化工作流 - Cluster Bootstrap Workflow。

编排完整的集群基础设施初始化流程：
1. 验证集群连接
2. 部署 ArgoCD
3. 部署监控栈（VictoriaMetrics + kube-prometheus-stack）
4. 部署日志栈（VictoriaLogs）
5. 验证所有组件状态
"""

from __future__ import annotations

from agno.agent import Agent
from agno.workflow import Step, StepOutput, Workflow


def _build_validation_step_fn(maintenance_agent: Agent):
    """构建集群验证的自定义步骤函数。"""

    async def validate_cluster(step_input) -> StepOutput:
        response = await maintenance_agent.arun(
            "请执行以下集群预检：\n"
            "1. 检查集群节点状态（是否全部 Ready）\n"
            "2. 检查核心组件状态（API Server, etcd, CoreDNS）\n"
            "3. 检查集群资源余量（CPU/内存至少 30% 空闲）\n"
            "4. 检查是否已存在 monitoring/logging 命名空间\n"
            "\n如果存在阻塞性问题，明确报告。"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=f"集群预检结果:\n{content}")

    return validate_cluster


def _build_verify_all_fn(maintenance_agent: Agent):
    """构建全局验证步骤。"""

    async def verify_all(step_input) -> StepOutput:
        previous = step_input.previous_step_content or ""
        response = await maintenance_agent.arun(
            "请验证以下基础设施组件的运行状态：\n"
            "1. ArgoCD Server Pod 是否正常运行\n"
            "2. VictoriaMetrics 是否正常接收指标\n"
            "3. kube-prometheus-stack 的 exporter 是否正常\n"
            "4. VictoriaLogs 是否正常接收日志\n"
            "\n请检查各命名空间中的 Pod 状态，确认无异常。\n"
            f"\n前序步骤信息: {previous[:500]}"
        )
        content = response.content if hasattr(response, "content") else str(response)
        return StepOutput(content=f"组件验证结果:\n{content}")

    return verify_all


def create_cluster_bootstrap_workflow(
    infra_deploy_agent: Agent,
    monitor_agent: Agent,
    logging_agent: Agent,
    maintenance_agent: Agent,
) -> Workflow:
    """创建集群初始化工作流。

    流程: 预检 → ArgoCD → 监控栈 → 日志栈 → 全局验证
    关键步骤需要人工确认。
    """
    return Workflow(
        name="ClusterBootstrap",
        description="集群基础设施初始化工作流：部署 ArgoCD、监控、日志系统",
        steps=[
            Step(
                name="validate_cluster",
                description="验证集群连接和基础条件",
                executor=_build_validation_step_fn(maintenance_agent),
                max_retries=2,
                timeout_seconds=120,
            ),
            Step(
                name="deploy_argocd",
                description="部署 ArgoCD GitOps 引擎",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="即将部署 ArgoCD 到集群，请确认是否继续？",
                timeout_seconds=600,
            ),
            Step(
                name="deploy_monitoring",
                description="部署 VictoriaMetrics + kube-prometheus-stack 监控栈",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="即将部署监控栈（VictoriaMetrics + kube-prometheus-stack），请确认是否继续？",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="deploy_logging",
                description="部署 VictoriaLogs 日志系统",
                agent=infra_deploy_agent,
                requires_confirmation=True,
                confirmation_message="即将部署日志系统（VictoriaLogs），请确认是否继续？",
                timeout_seconds=600,
                add_workflow_history=True,
            ),
            Step(
                name="verify_all_components",
                description="验证所有组件运行状态",
                executor=_build_verify_all_fn(maintenance_agent),
                timeout_seconds=180,
                add_workflow_history=True,
            ),
        ],
    )
